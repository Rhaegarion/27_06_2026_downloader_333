"""
Add, test, edit and remove databases without touching code.

Databases added from the app are written to  sources.d/<name>.yaml  next to
config.yaml (one file per database) and loaded together with the
`sources:` list in config.yaml. Databases defined in config.yaml itself are
shown in the app but can only be changed in config.yaml.

Used by backend/api/sources.py (the Data Sources page) and usable from a
Python shell.
"""
from __future__ import annotations

import difflib
import hmac
import re
import shutil
import time
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from sqlalchemy import create_engine, inspect, text

from backend.core.app_config import (
    REQUIRED_FIELDS, STANDARD_FIELDS, SourceConfig, get_settings, reload_settings, sources_dir,
)
from backend.services.sources import SourceAdapter, _split_table, build_url, get_registry

MASK = "********"

FIELD_LABELS = {
    "event_id": "Event ID / unique row id", "wan_no": "Wan No (cited in reports)",
    "date": "Call date (or date-time)", "time": "Start time", "end_time": "End time",
    "duration": "Duration", "calling_no": "Calling number", "called_no": "Called number",
    "calling_party": "Calling party", "called_party": "Called party",
    "calling_country": "Calling country", "called_country": "Called country",
    "subject": "Subject", "gist": "Gist / message text", "summary": "Summary",
    "comments": "Comments / remarks", "category": "Category", "language": "Language",
    "call_reference": "Call reference no",
}

# Column-name synonyms used to pre-fill the mapping (compared lower-case, letters/digits only)
SYNONYMS = {
    "event_id": ["eventid", "messageid", "msgid", "callid", "recordid", "id", "sno", "slno", "filename"],
    "wan_no": ["wanno", "messageno", "msgno", "wannumber"],
    "date": ["wandate", "messagedate", "calldate", "date", "datetime", "calldatetime", "eventdate", "msgdate"],
    "time": ["starttime", "calltime", "time", "start"],
    "end_time": ["endtime", "end"],
    "duration": ["duration", "callduration", "dur", "durationsec"],
    "calling_no": ["clgno", "callingno", "callingnumber", "aparty", "anumber", "caller", "callerno",
                   "fromno", "source", "msisdna"],
    "called_no": ["cldno", "calledno", "callednumber", "bparty", "bnumber", "callee", "calleeno",
                  "tono", "target", "msisdnb"],
    "calling_party": ["clgpty", "callingparty", "callername", "clgname"],
    "called_party": ["cldpty", "calledparty", "calleename", "cldname"],
    "calling_country": ["clgcountry", "callingcountry", "acountry"],
    "called_country": ["cldcountry", "calledcountry", "bcountry"],
    "subject": ["msgsubject", "subject"],
    "gist": ["msggist", "gist", "msgtext", "messagetext", "transcript", "content", "text", "message"],
    "summary": ["summary", "msgsummary"],
    "comments": ["comments", "comment", "remarks", "remark"],
    "category": ["category", "msgcategory", "cat", "classification", "topic", "subjectcategory"],
    "language": ["language", "languageofcall", "lang", "msglanguage"],
    "call_reference": ["callreferenceno", "callreference", "callref", "referenceno", "refno"],
}


def _key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


# ---------------------------------------------------------------------------
# PIN
# ---------------------------------------------------------------------------
def pin_required() -> bool:
    return bool(get_settings().admin.pin)


def check_pin(pin: Optional[str]) -> bool:
    expected = get_settings().admin.pin
    return not expected or hmac.compare_digest(str(pin or ""), expected)


# ---------------------------------------------------------------------------
# Listing
# ---------------------------------------------------------------------------
def _public(src: SourceConfig) -> Dict:
    d = src.model_dump()
    if d["connection"].get("password"):
        d["connection"]["password"] = MASK
    if d["connection"].get("url"):
        d["connection"]["url"] = re.sub(r"://([^:/@]+):[^@]*@", r"://\1:" + MASK + "@",
                                        d["connection"]["url"])
    d["editable"] = src.origin != "config.yaml"
    return d


def list_sources(with_status: bool = True) -> Dict:
    st = get_settings()
    reg = get_registry() if with_status else None
    out = []
    for src in st.sources:
        d = _public(src)
        if reg and src.name in reg.adapters:
            d["status"] = reg.adapters[src.name].validate()
        out.append(d)
    return {"sources": out, "load_errors": st.load_errors, "pin_required": pin_required(),
            "fields": [{"field": f, "label": FIELD_LABELS[f], "required": f in REQUIRED_FIELDS}
                       for f in STANDARD_FIELDS]}


# ---------------------------------------------------------------------------
# Exploring a database before saving it
# ---------------------------------------------------------------------------
def _spec_to_config(spec: Dict, need_columns: bool = False) -> SourceConfig:
    spec = dict(spec)
    spec.setdefault("name", "NEW")
    spec.setdefault("table", "x")
    cols = spec.get("columns") or {}
    if not need_columns:
        cols = {"calling_no": "a", "called_no": "b", "date": "c", **cols}
    spec["columns"] = {k: v for k, v in cols.items() if v}
    _fill_masked_password(spec)
    return SourceConfig.model_validate(spec)


def _fill_masked_password(spec: Dict) -> None:
    """The page never receives real passwords. If it sends the mask back,
    reuse the saved password of the source being edited."""
    conn = spec.get("connection") or {}
    if conn.get("password") == MASK:
        old = next((s for s in get_settings().sources
                    if s.name.lower() == str(spec.get("original_name") or spec.get("name", "")).lower()),
                   None)
        conn["password"] = old.connection.password if old else ""
        spec["connection"] = conn
    spec.pop("original_name", None)


def _engine(cfg: SourceConfig):
    args = {"mssql": {"timeout": 10}, "mysql": {"connection_timeout": 10}}.get(cfg.type, {})
    return create_engine(build_url(cfg), pool_pre_ping=True, future=True, connect_args=args)


def list_databases(spec: Dict) -> List[str]:
    cfg = _spec_to_config(spec)
    eng = _engine(cfg)
    try:
        q = {"mssql": "SELECT name FROM sys.databases ORDER BY name",
             "mysql": "SHOW DATABASES",
             "postgres": "SELECT datname FROM pg_database WHERE NOT datistemplate ORDER BY 1"}.get(cfg.type)
        if not q:
            return []
        with eng.connect() as conn:
            return [r[0] for r in conn.execute(text(q))]
    finally:
        eng.dispose()


def list_tables(spec: Dict) -> List[str]:
    cfg = _spec_to_config(spec)
    eng = _engine(cfg)
    try:
        insp = inspect(eng)
        if cfg.type in ("mssql", "postgres"):
            out = []
            for schema in insp.get_schema_names():
                if schema in ("sys", "INFORMATION_SCHEMA", "information_schema", "pg_catalog",
                              "guest", "pg_toast") or schema.startswith("db_"):
                    continue
                names = insp.get_table_names(schema=schema) + insp.get_view_names(schema=schema)
                out += [f"{schema}.{n}" for n in names]
            return sorted(out)
        return sorted(insp.get_table_names() + insp.get_view_names())
    finally:
        eng.dispose()


def list_columns(spec: Dict) -> Dict:
    """Columns of spec['table'] plus a suggested mapping."""
    cfg = _spec_to_config(spec)
    eng = _engine(cfg)
    try:
        schema, table = _split_table(spec["table"])
        cols = inspect(eng).get_columns(table, schema=schema)
        columns = [{"name": c["name"], "type": str(c["type"])} for c in cols]
        return {"columns": columns, "suggested": suggest_mapping([c["name"] for c in columns])}
    finally:
        eng.dispose()


def suggest_mapping(column_names: List[str]) -> Dict[str, str]:
    """Best guess of standard field -> column. Each column is used once."""
    by_key = {_key(c): c for c in column_names}
    used, out = set(), {}
    # pass 1: exact synonym, in synonym priority order
    for field in STANDARD_FIELDS:
        for syn in SYNONYMS.get(field, []):
            col = by_key.get(syn)
            if col and col not in used:
                out[field] = col
                used.add(col)
                break
    # pass 2: close spelling for fields still empty
    for field in STANDARD_FIELDS:
        if field in out:
            continue
        free = [k for k, c in by_key.items() if c not in used]
        best, score = None, 0.0
        for syn in SYNONYMS.get(field, []) + [_key(field)]:
            for k in free:
                r = difflib.SequenceMatcher(None, syn, k).ratio()
                if r > score:
                    best, score = k, r
        if best and score >= 0.86:
            out[field] = by_key[best]
            used.add(by_key[best])
    return out


def test_source(spec: Dict) -> Dict:
    """Connect, check every mapped column, and return 3 sample records in
    standard form so the user can see the mapping is right."""
    try:
        cfg = _spec_to_config(spec, need_columns=True)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": _clean_err(e), "missing_columns": [], "sample": []}
    from backend.core.app_config import phone_rules
    st = get_settings()
    ad = SourceAdapter(cfg, _engine(cfg), phone_rules(st), st.numbers.strip_chars)
    try:
        status = ad.validate()
        sample = []
        if status["ok"]:
            with ad.engine.connect() as conn:
                rows = conn.execute(ad._select_standard().limit(3)).mappings().fetchall()
            sample = [ad._post(r) for r in rows]
            for r in sample:
                for k in ("gist", "summary", "comments"):
                    if isinstance(r.get(k), str) and len(r[k]) > 160:
                        r[k] = r[k][:160] + "..."
        return {**status, "sample": sample}
    finally:
        ad.engine.dispose()


def _clean_err(e: Exception) -> str:
    msg = str(e)
    if hasattr(e, "errors"):
        try:
            msg = "; ".join(f"{'.'.join(str(x) for x in er['loc'])}: {er['msg']}" for er in e.errors())
        except Exception:  # noqa: BLE001
            pass
    return msg[:600]


# ---------------------------------------------------------------------------
# Saving / removing
# ---------------------------------------------------------------------------
def _slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_") or "source"


def save_source(spec: Dict, require_test: bool = True) -> Dict:
    original = str(spec.get("original_name") or "").strip()
    spec = {k: v for k, v in spec.items() if k not in ("editable", "status", "origin")}
    try:
        cfg = _spec_to_config(spec, need_columns=True)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": _clean_err(e)}
    st = get_settings()
    for s in st.sources:
        if s.name.lower() == cfg.name.lower() and s.name.lower() != original.lower():
            return {"ok": False, "error": f"A database named '{s.name}' already exists ({s.origin})."}
        if original and s.name.lower() == original.lower() and s.origin == "config.yaml":
            return {"ok": False, "error": f"'{s.name}' is defined in config.yaml; edit it there."}
    if require_test and cfg.enabled:
        t = test_source({**cfg.model_dump()})
        if not t["ok"]:
            return {"ok": False, "error": "Test failed: " + (t.get("error") or
                    f"columns not found: {t.get('missing_columns')}"), "test": t}

    folder = sources_dir(st)
    folder.mkdir(parents=True, exist_ok=True)
    data = cfg.model_dump(exclude={"origin"})
    data["connection"] = {k: v for k, v in data["connection"].items() if v not in (None, "")}
    if cfg.type != "mssql":
        for k in ("driver", "trusted_connection", "trust_server_certificate"):
            data["connection"].pop(k, None)
    target = folder / f"{_slug(cfg.name)}.yaml"
    header = (f"# INTEL-X data source '{cfg.name}', saved from the Data Sources page on "
              f"{time.strftime('%Y-%m-%d %H:%M')}.\n# You can edit this file by hand; restart or "
              f"press Reload on the page afterwards.\n")
    tmp = target.with_suffix(".yaml.tmp")
    tmp.write_text(header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    tmp.replace(target)
    # renamed: remove the old file
    if original and original.lower() != cfg.name.lower():
        old = folder / f"{_slug(original)}.yaml"
        if old.exists() and old != target:
            _to_trash(old)
    reload_settings()
    return {"ok": True, "file": str(target), "sources": list_sources(with_status=False)["sources"]}


def _to_trash(f: Path) -> None:
    trash = f.parent / ".removed"
    trash.mkdir(exist_ok=True)
    shutil.move(str(f), str(trash / f"{f.stem}.{time.strftime('%Y%m%d-%H%M%S')}.yaml"))


def remove_source(name: str) -> Dict:
    st = get_settings()
    src = next((s for s in st.sources if s.name.lower() == name.lower()), None)
    if not src:
        return {"ok": False, "error": f"No database named '{name}'."}
    if src.origin == "config.yaml":
        return {"ok": False, "error": f"'{src.name}' is defined in config.yaml; remove it there."}
    f = sources_dir(st) / Path(src.origin).name
    if f.exists():
        _to_trash(f)      # kept in sources.d/.removed, never deleted outright
    reload_settings()
    return {"ok": True}


def set_enabled(name: str, enabled: bool) -> Dict:
    src = next((s for s in get_settings().sources if s.name.lower() == name.lower()), None)
    if not src:
        return {"ok": False, "error": f"No database named '{name}'."}
    if src.origin == "config.yaml":
        return {"ok": False, "error": f"'{src.name}' is defined in config.yaml; set enabled there."}
    d = src.model_dump()
    d["enabled"] = enabled
    d["original_name"] = src.name
    return save_source(d, require_test=False)


def reload() -> Dict:
    st = reload_settings()
    return {"ok": True, "load_errors": st.load_errors}


__all__ = ["list_sources", "list_databases", "list_tables", "list_columns", "suggest_mapping",
           "test_source", "save_source", "remove_source", "set_enabled", "reload", "check_pin",
           "pin_required"]
