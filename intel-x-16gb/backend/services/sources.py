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

from backend.core.config import SourceConfig, Settings, STANDARD_FIELDS

log = logging.getLogger("intelx.sources")

# MSSQL allows at most 2100 bound parameters per statement.
IN_CHUNK = 500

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
            return URL.create("mssql+pyodbc", host=c.host, port=c.port or 1433,
                              database=c.database, query=query)
        return URL.create("mssql+pyodbc", username=c.user, password=c.password,
                          host=c.host, port=c.port or 1433, database=c.database, query=query)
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
    def __init__(self, cfg: SourceConfig, engine: Optional[Engine] = None):
        self.cfg = cfg
        self.name = cfg.name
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

    def _number_match(self, column, numbers: Sequence[str]):
        n = self.cfg.match_last_digits
        if n and n > 0:
            return or_(*[column.like(f"%{str(x)[-n:]}") for x in numbers])
        return column.in_(list(numbers))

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
        return [{k: _jsonable(v) for k, v in r.items()} for r in rows]

    def contacts_of(self, numbers: Iterable[str]) -> Dict[str, Set[str]]:
        """{number: set(other parties)} for Network Links BFS."""
        numbers = [str(n) for n in numbers]
        out: Dict[str, Set[str]] = {n: set() for n in numbers}
        a, b = self.col("calling_no"), self.col("called_no")
        for i in range(0, len(numbers), IN_CHUNK):
            chunk = numbers[i:i + IN_CHUNK]
            q1 = select(a.label("me"), b.label("other")).where(a.in_(chunk))
            q2 = select(b.label("me"), a.label("other")).where(b.in_(chunk))
            stmt = union(q1, q2)
            with self.engine.connect() as conn:
                for r in conn.execute(stmt).mappings():
                    me, other = str(r["me"]), str(r["other"])
                    if me in out and other and other != me:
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
        engines = engines or {}
        self.adapters: Dict[str, SourceAdapter] = {
            s.name: SourceAdapter(s, engines.get(s.name)) for s in settings.enabled_sources()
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
        from backend.core.config import settings
        _registry = SourceRegistry(settings)
    return _registry
