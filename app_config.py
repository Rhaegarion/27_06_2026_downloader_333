"""
INTEL-X configuration loader.

Reads config.yaml once at startup. Lookup order:
  1. INTELX_CONFIG environment variable (full path)
  2. config.yaml next to the packaged exe (PyInstaller) or next to main.py
Every service imports `settings` from here instead of hardcoding names.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from pydantic import BaseModel, Field, field_validator

REQUIRED_FIELDS = ("calling_no", "called_no", "date")
STANDARD_FIELDS = (
    "event_id", "wan_no", "date", "time", "end_time", "calling_no", "called_no",
    "duration", "calling_party", "called_party", "calling_country", "called_country",
    "subject", "gist", "summary", "comments", "category", "language", "call_reference",
)
SUPPORTED_TYPES = ("mssql", "mysql", "postgres", "sqlite")


class ConnectionConfig(BaseModel):
    host: str = "localhost"
    port: Optional[int] = None
    database: str = ""
    user: str = ""
    password: str = ""
    driver: str = "ODBC Driver 18 for SQL Server"
    trusted_connection: bool = False
    trust_server_certificate: bool = True
    url: Optional[str] = None


class SourceConfig(BaseModel):
    name: str
    type: str
    enabled: bool = True
    connection: ConnectionConfig = Field(default_factory=ConnectionConfig)
    table: str
    columns: Dict[str, str]
    number_match: str = "smart"      # smart = ignore country code/spaces/dashes; exact = as stored
    use_in: List[str] = Field(default_factory=lambda: ["fetch", "network", "db_analyst"])
    description: str = ""
    origin: str = "config.yaml"      # set by the loader: config.yaml or sources.d/<file>

    @field_validator("type")
    @classmethod
    def _check_type(cls, v: str) -> str:
        v = v.lower().strip()
        if v not in SUPPORTED_TYPES:
            raise ValueError(f"type must be one of {SUPPORTED_TYPES}, got '{v}'")
        return v

    @field_validator("columns")
    @classmethod
    def _check_columns(cls, v: Dict[str, str]) -> Dict[str, str]:
        unknown = [k for k in v if k not in STANDARD_FIELDS]
        if unknown:
            raise ValueError(f"unknown standard field(s) {unknown}; allowed: {STANDARD_FIELDS}")
        missing = [k for k in REQUIRED_FIELDS if not v.get(k)]
        if missing:
            raise ValueError(f"columns must map required field(s) {missing}")
        return v


class NumbersConfig(BaseModel):
    default_country_code: str = "91"
    national_digits: int = 10
    local_prefixes: str = "6789"
    match_digits: int = 10
    strip_chars: str = " -+().'"


class OsintConfig(BaseModel):
    source: str = "MAIN"              # which sources: entry holds the OSINT table
    table: str = "dbo.OsintProfiles"
    columns: Dict[str, str] = Field(default_factory=lambda: {
        "person_ref": "Person_Ref", "name": "Target_Name", "phone": "Phone_no",
        "phone_key": "Phone_Key", "email": "Email_id", "country": "Country",
        "address": "Address", "dob": "Date_Of_Birth", "photo": "Other_photo",
        "remarks": "Remarks"})


class AdminConfig(BaseModel):
    pin: str = ""                    # if set, the Data Sources page asks for it before changes
    sources_dir: str = "sources.d"   # databases added from the app are saved here


class PathsConfig(BaseModel):
    reports_dir: str = "./reports"


class LLMConfig(BaseModel):
    base_url: str = "http://localhost:11434"
    model_report: str = "gemma4:26b"
    model_notes: str = "gemma4:26b"
    model_chat: str = "gemma4:26b"
    model_sql: str = "gemma4:26b"
    temperature_report: float = 0.3
    temperature_notes: float = 0.1
    temperature_chat: float = 0.4
    temperature_sql: float = 0.1
    top_p: float = 0.9
    repeat_penalty: float = 1.1
    num_ctx: int = 8192
    num_predict_notes: int = 900
    num_predict_section: int = 1200
    keep_alive: str = "30m"
    seed: Optional[int] = None
    timeout_seconds: int = 900


class EmbeddingConfig(BaseModel):
    model: str = "embeddinggemma"
    dimensions: int = 768
    chunk_size_words: int = 300
    chunk_overlap_words: int = 50
    top_k: int = 5


class SectionSpec(BaseModel):
    title: str
    guidance: str = ""


class CategorySpec(BaseModel):
    format: str                      # key into report.formats
    weight: float = 1.0              # importance multiplier for scoring
    aliases: List[str] = Field(default_factory=list)


class FormatSpec(BaseModel):
    title: str
    sections: List[SectionSpec]


class ReportConfig(BaseModel):
    records_per_batch: int = 20
    gist_max_chars: int = 600
    running_summary_sentences: int = 3
    # category matching
    fuzzy_threshold: float = 0.82
    unknown_weight: float = 0.3
    # format selection
    general_format: str = "general"
    primary_min_share: float = 0.25      # below this, use the general format
    secondary_min_share: float = 0.15    # other formats this strong add sections
    max_secondary_formats: int = 2
    secondary_sections_each: int = 2
    # report skeleton
    summary_section: SectionSpec = Field(default_factory=lambda: SectionSpec(title="Joint Summary"))
    opening_sections: List[SectionSpec] = Field(default_factory=list)
    closing_sections: List[SectionSpec] = Field(default_factory=list)
    categories: Dict[str, CategorySpec] = Field(default_factory=dict)
    formats: Dict[str, FormatSpec] = Field(default_factory=dict)

    def check(self) -> None:
        if self.formats and self.general_format not in self.formats:
            raise ValueError(f"general_format '{self.general_format}' not in report.formats")
        bad = {n: c.format for n, c in self.categories.items() if c.format not in self.formats}
        if bad:
            raise ValueError(f"categories point to unknown formats: {bad}")


class Settings(BaseModel):
    sources: List[SourceConfig] = Field(default_factory=list)
    numbers: NumbersConfig = Field(default_factory=NumbersConfig)
    admin: AdminConfig = Field(default_factory=AdminConfig)
    load_errors: List[str] = Field(default_factory=list)   # filled by the loader
    osint: OsintConfig = Field(default_factory=OsintConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    report: ReportConfig = Field(default_factory=ReportConfig)

    @field_validator("sources")
    @classmethod
    def _unique_names(cls, v: List[SourceConfig]) -> List[SourceConfig]:
        names = [s.name for s in v]
        dupes = {n for n in names if names.count(n) > 1}
        if dupes:
            raise ValueError(f"duplicate source name(s): {sorted(dupes)}")
        return v

    def enabled_sources(self, capability: Optional[str] = None) -> List[SourceConfig]:
        return [
            s for s in self.sources
            if s.enabled and (capability is None or capability in s.use_in)
        ]


def app_dir() -> Path:
    """Folder holding the exe when packaged, else the project root."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def config_path() -> Path:
    env = os.environ.get("INTELX_CONFIG")
    return Path(env) if env else app_dir() / "config.yaml"


def sources_dir(st: Optional["Settings"] = None, cfg_file: Optional[Path] = None) -> Path:
    st = st or settings
    p = Path(st.admin.sources_dir)
    return p if p.is_absolute() else (cfg_file or config_path()).parent / p


def _load_extra_sources(folder: Path) -> tuple[list, list]:
    """Each *.yaml in sources.d holds ONE source block. A broken file is
    reported in load_errors and skipped, so it can't stop the app starting."""
    extra, errors = [], []
    if not folder.is_dir():
        return extra, errors
    for f in sorted(folder.glob("*.yaml")):
        try:
            with open(f, "r", encoding="utf-8") as fh:
                raw = yaml.safe_load(fh) or {}
            src = SourceConfig.model_validate(raw)
            src.origin = f"{folder.name}/{f.name}"
            extra.append(src)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{folder.name}/{f.name}: {e}")
    return extra, errors


def load_settings(path: Optional[Path] = None) -> Settings:
    path = Path(path) if path else config_path()
    if not path.exists():
        raise FileNotFoundError(f"INTEL-X config not found: {path}")
    with open(path, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    st = Settings.model_validate(raw)
    st.report.check()
    extra, errors = _load_extra_sources(sources_dir(st, path))
    names = {s.name.lower() for s in st.sources}
    for src in extra:
        if src.name.lower() in names:
            errors.append(f"{src.origin}: name '{src.name}' already used; skipped")
            continue
        names.add(src.name.lower())
        st.sources.append(src)
    st.load_errors = errors
    return st


settings: Settings = load_settings() if config_path().exists() else Settings()


def get_settings() -> Settings:
    """Always the current settings (use this instead of importing `settings`
    in code that must see databases added from the app)."""
    return settings


def reload_settings() -> Settings:
    """Re-read config.yaml + sources.d and rebuild database connections."""
    global settings
    settings = load_settings()
    try:
        from backend.services import sources as _src
        _src.reset_registry()
    except ImportError:
        pass
    return settings


def phone_rules(st: Optional[Settings] = None):
    from backend.services.phone import PhoneRules
    n = (st or settings).numbers
    return PhoneRules(n.default_country_code, n.national_digits, n.local_prefixes, n.match_digits)
