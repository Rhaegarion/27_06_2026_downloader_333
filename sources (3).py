"""
Pluggable data sources for INTEL-X.

Each `sources:` block in config.yaml becomes one SourceAdapter. Adapters turn
the user's own table/column names into INTEL-X's standard record dicts, so the
rest of the app never needs to know which database a record came from.

Adding a database = adding a config block. No code changes.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, time, timedelta
from typing import Dict, Iterable, List, Optional, Sequence, Set

from sqlalchemy import (
    MetaData, Table, and_, create_engine, func, literal, or_, select, union,
)
from sqlalchemy.engine import URL, Engine

from backend.core.app_config import SourceConfig, Settings, STANDARD_FIELDS
from backend.services.phone import PhoneRules

log = logging.getLogger("intelx.sources")

# MSSQL allows at most 2100 bound parameters per statement.
IN_CHUNK = 500
LIKE_CHUNK = 40          # numbers per query when matching by suffix

DIALECT_NOTES = {
    "mssql": "Microsoft SQL Server (T-SQL). Use TOP n, not LIMIT. Use square brackets "
             "for odd column names. Dates: CAST(col AS date), DATEADD, DATEDIFF.",
    "mysql": "MySQL. Use LIMIT n. Use backticks for odd column names. Dates: DATE(col).",
    "postgres": "PostgreSQL. Use LIMIT n. Use double quotes for odd column names.",
    "sqlite": "SQLite. Use LIMIT n.",
}


def build_url(src: SourceConfig) -> URL | str:
    c = src.connection
    if c.url:
        return c.url
    if src.type == "mssql":
        query = {"driver": c.driver}
        if c.trust_server_certificate:
            query["TrustServerCertificate"] = "yes"
        if c.trusted_connection:
            query["Trusted_Connection"] = "yes"
            return URL.create("mssql+pyodbc", host=c.host, port=c.port,
                              database=c.database, query=query)
        # port left empty = driver default (1433), and required for named
        # instances such as  localhost\SQLEXPRESS  (SQL Browser finds the port)
        return URL.create("mssql+pyodbc", username=c.user, password=c.password,
                          host=c.host, port=c.port, database=c.database, query=query)
    if src.type == "mysql":
        return URL.create("mysql+mysqlconnector", username=c.user, password=c.password,
                          host=c.host, port=c.port or 3306, database=c.database)
    if src.type == "postgres":
        return URL.create("postgresql+psycopg2", username=c.user, password=c.password,
                          host=c.host, port=c.port or 5432, database=c.database)
    if src.type == "sqlite":
        return f"sqlite:///{c.database}"
    raise ValueError(f"Unsupported source type: {src.type}")


def _split_table(name: str) -> tuple[Optional[str], str]:
    if "." in name:
        schema, table = name.rsplit(".", 1)
        return schema, table
    return None, name


def _jsonable(v):
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, date):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, time):
        return v.strftime("%H:%M:%S")
    if isinstance(v, timedelta):
        return int(v.total_seconds())
    return v


class SourceAdapter:
    def __init__(self, cfg: SourceConfig, engine: Optional[Engine] = None,
                 rules: Optional[PhoneRules] = None, strip_chars: str = " -+().'"):
        self.cfg = cfg
        self.name = cfg.name
        self.rules = rules or PhoneRules()
        self.strip_chars = strip_chars
        self.engine = engine or create_engine(build_url(cfg), pool_pre_ping=True, future=True)
        self._table: Optional[Table] = None

    # -- table / column handling -------------------------------------------
    @property
    def table(self) -> Table:
        if self._table is None:
            schema, tname = _split_table(self.cfg.table)
            self._table = Table(tname, MetaData(), schema=schema, autoload_with=self.engine)
        return self._table

    def col(self, field: str):
        return self.table.c[self.cfg.columns[field]]

    def has(self, field: str) -> bool:
        return field in self.cfg.columns

    def _select_standard(self):
        cols = [self.col(f).label(f) for f in STANDARD_FIELDS if self.has(f)]
        cols.append(literal(self.name).label("source"))
        return select(*cols)

    def _stripped(self, column):
        """SQL expression: the column with spaces, dashes, +, brackets removed."""
        expr = column
        for ch in self.strip_chars:
            expr = func.replace(expr, ch, "")
        return expr

    def _number_match(self, column, numbers: Sequence[str]):
        if self.cfg.number_match == "exact":
            return column.in_([str(x) for x in numbers])
        # smart: compare the last N digits, whatever prefix/format is stored
        keys = sorted({self.rules.match_key(x) for x in numbers if self.rules.match_key(x)})
        stripped = self._stripped(column)
        # short codes (< 7 digits) must match exactly, or they'd match thousands of numbers
        return or_(*[stripped.like(f"%{k}") if len(k) >= 7 else stripped == k for k in keys])

    def _post(self, row: Dict) -> Dict:
        r = {k: _jsonable(v) for k, v in row.items()}
        for side in ("calling", "called"):
            raw = r.get(f"{side}_no")
            canon = self.rules.canonical(raw)
            r[f"{side}_no_raw"] = raw
            r[f"{side}_no"] = canon or raw
            if not r.get(f"{side}_country"):
                r[f"{side}_country"] = self.rules.country_of(canon) or ""
        return r

    # -- health ---------------------------------------------------------------
    def validate(self) -> Dict:
        """Connect, reflect the table and confirm every mapped column exists."""
        status = {"name": self.name, "type": self.cfg.type, "table": self.cfg.table,
                  "ok": False, "missing_columns": [], "error": None}
        try:
            existing = {c.name.lower() for c in self.table.columns}
            missing = [f"{f} -> {c}" for f, c in self.cfg.columns.items()
                       if c.lower() not in existing]
            status["missing_columns"] = missing
            if not missing:
                with self.engine.connect() as conn:
                    conn.execute(select(func.count()).select_from(self.table)).scalar()
                status["ok"] = True
        except Exception as e:  # noqa: BLE001 - reported to the UI
            status["error"] = f"{type(e).__name__}: {e}"
        return status

    # -- queries --------------------------------------------------------------
    def fetch_records(self, number: str, start: date, end: date) -> List[Dict]:
        """All calls to/from `number` between start and end (inclusive)."""
        d = self.col("date")
        end_excl = end + timedelta(days=1)
        stmt = (
            self._select_standard()
            .where(or_(self._number_match(self.col("calling_no"), [number]),
                       self._number_match(self.col("called_no"), [number])))
            .where(and_(d >= start, d < end_excl))
            .order_by(d)
        )
        with self.engine.connect() as conn:
            rows = conn.execute(stmt).mappings().fetchall()
        return [self._post(r) for r in rows]

    def contacts_of(self, numbers: Iterable[str]) -> Dict[str, Set[str]]:
        """{number: set(other parties, canonical)} for Network Links BFS.
        Keys are the numbers exactly as passed in."""
        numbers = [str(n) for n in numbers]
        out: Dict[str, Set[str]] = {n: set() for n in numbers}
        a, b = self.col("calling_no"), self.col("called_no")
        R = self.rules
        if self.cfg.number_match == "exact":
            by_key = {n: n for n in numbers}
            keyf = str
            step = IN_CHUNK
        else:
            by_key = {R.match_key(n): n for n in numbers}
            keyf = R.match_key
            step = LIKE_CHUNK
        for i in range(0, len(numbers), step):
            chunk = numbers[i:i + step]
            q1 = select(a.label("me"), b.label("other")).where(self._number_match(a, chunk))
            q2 = select(b.label("me"), a.label("other")).where(self._number_match(b, chunk))
            with self.engine.connect() as conn:
                for r in conn.execute(union(q1, q2)).mappings():
                    me = by_key.get(keyf(r["me"]))
                    other = R.canonical(r["other"]) or str(r["other"] or "")
                    if me is not None and other and not R.same(other, me):
                        out[me].add(other)
        return out

    def schema_for_llm(self) -> str:
        """Table description for the DB Analyst prompt."""
        lines = [f"Source {self.name} - table {self.cfg.table}",
                 f"SQL dialect: {DIALECT_NOTES.get(self.cfg.type, self.cfg.type)}",
                 "Columns (meaning -> real column name, type):"]
        for field, colname in self.cfg.columns.items():
            try:
                ctype = str(self.table.c[colname].type)
            except Exception:  # noqa: BLE001
                ctype = "?"
            lines.append(f"  {field} -> {colname} ({ctype})")
        return "\n".join(lines)


class SourceRegistry:
    def __init__(self, settings: Settings, engines: Optional[Dict[str, Engine]] = None):
        from backend.core.app_config import phone_rules
        engines = engines or {}
        rules = phone_rules(settings)
        self.adapters: Dict[str, SourceAdapter] = {
            s.name: SourceAdapter(s, engines.get(s.name), rules, settings.numbers.strip_chars)
            for s in settings.enabled_sources()
        }

    def for_capability(self, capability: str) -> List[SourceAdapter]:
        return [a for a in self.adapters.values() if capability in a.cfg.use_in]

    def get(self, name: str) -> SourceAdapter:
        return self.adapters[name]

    def validate_all(self) -> List[Dict]:
        return [a.validate() for a in self.adapters.values()]

    def fetch_all(self, number: str, start: date, end: date) -> Dict:
        """Merged records from every fetch source, sorted by date then time.
        A failing source is reported, not fatal."""
        records: List[Dict] = []
        errors: Dict[str, str] = {}
        for a in self.for_capability("fetch"):
            try:
                records.extend(a.fetch_records(number, start, end))
            except Exception as e:  # noqa: BLE001
                log.exception("fetch failed for source %s", a.name)
                errors[a.name] = f"{type(e).__name__}: {e}"
        records.sort(key=lambda r: (str(r.get("date") or ""), str(r.get("time") or "")))
        return {"records": records, "errors": errors}

    def contacts_of(self, numbers: Iterable[str]) -> Dict[str, Set[str]]:
        numbers = list(numbers)
        merged: Dict[str, Set[str]] = {str(n): set() for n in numbers}
        for a in self.for_capability("network"):
            try:
                for k, v in a.contacts_of(numbers).items():
                    merged.setdefault(k, set()).update(v)
            except Exception:  # noqa: BLE001
                log.exception("contacts_of failed for source %s", a.name)
        return merged


_registry: Optional[SourceRegistry] = None


def get_registry() -> SourceRegistry:
    global _registry
    if _registry is None:
        from backend.core.app_config import get_settings
        _registry = SourceRegistry(get_settings())
    return _registry


def reset_registry() -> None:
    """Drop all connections; the next get_registry() rebuilds from settings."""
    global _registry
    if _registry is not None:
        for a in _registry.adapters.values():
            try:
                a.engine.dispose()
            except Exception:  # noqa: BLE001
                pass
    _registry = None
