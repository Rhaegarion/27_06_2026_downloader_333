"""Offline end-to-end test: SQLite shaped like MessageDetails stands in for MSSQL,
a fake LLM stands in for Ollama. Uses the real config.yaml report settings."""
import json, random, re, sqlite3, sys, tempfile, os
from datetime import date, datetime, timedelta
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.core.app_config import load_settings
from backend.services.sources import SourceRegistry
from backend.services.report_pipeline import StagedReportGenerator, est_tokens

random.seed(7)
T = "+919876543210"
cats = (["Cattle smugling"] * 30 + ["Hawala*"] * 12 + ["Miscellaneous"] * 40
        + ["Business"] * 8 + ["Narcotic"] * 10 + [""] * 5)
db = os.path.join(tempfile.mkdtemp(), "md.db")
c = sqlite3.connect(db)
c.execute("""CREATE TABLE MessageDetails (MessageId INTEGER PRIMARY KEY, MessageNo TEXT,
  MessageDate TEXT, StartTime TEXT, EndTime TEXT, Duration TEXT, CallingNo TEXT, CalledNo TEXT,
  CallingParty TEXT, CalledParty TEXT, LanguageOfCall TEXT, Subject TEXT, MsgText TEXT,
  Summary TEXT, Comments TEXT, CallReferenceNo TEXT, Category TEXT)""")
for i in range(400):
    other = random.choice(["+8801", "008801", "8801"]) + str(random.randint(700000000, 700000030))
    tgt = random.choice(["+919876543210", "919876543210", "09876543210", "9876543210", "98765 43210", "+91-98765-43210"])
    a, b = (tgt, other) if i % 2 else (other, tgt)
    d = datetime(2026, 3, 1) + timedelta(hours=5 * i)
    c.execute("INSERT INTO MessageDetails VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (f"W{1000+i}", d.strftime("%Y-%m-%d %H:%M:%S"), d.strftime("%H:%M:%S"), "", "120",
               a, b, "Rafiq", "Unknown male", "Bengali", "cattle consignment",
               "Discussed moving 40 head of cattle across the river near the BOP at night; payment via hawala 2 lakh. " * 2,
               "", "", f"REF{i}", random.choice(cats)))
c.commit(); c.close()

s = load_settings(ROOT / "config.yaml")
base = next(x for x in s.sources if x.name == "MAIN")
src = base.model_copy(update={
    "type": "sqlite", "table": "MessageDetails",
    "connection": base.connection.model_copy(update={"database": db}),
    "columns": {**base.columns, "category": "Category"}, "enabled": True})
s = s.model_copy(update={"sources": [src],
                         "llm": s.llm.model_copy(update={"num_ctx": 8192})})
reg = SourceRegistry(s)
print("validate:", reg.validate_all())
recs = reg.fetch_all("9876543210", date(2026, 3, 1), date(2026, 12, 31))["records"]
print("records:", len(recs), "| fields:", sorted(recs[0].keys()))
print("numbers:", sorted({r["calling_no_raw"] for r in recs})[:8], "->", sorted({r["calling_no"] for r in recs})[:3])
print("countries:", sorted({r["calling_country"] for r in recs} | {r["called_country"] for r in recs}))
assert len(recs) == 400, "every number format must be found"
cont = reg.contacts_of(["09876543210"])["09876543210"]
print("contacts:", len(cont), sorted(cont)[:3])
assert len(cont) == 31 and all(c.startswith("+8801") for c in cont)

calls = []
def fake(prompt, *, temperature, num_predict, json_mode=False, model=None):
    calls.append(est_tokens(prompt) + num_predict)
    if json_mode:
        ids = re.findall(r"^\[(\S+)\]", prompt, re.M)
        return json.dumps({"notes": [{"id": i, "date": "", "point": "Cattle moved across river near BOP; hawala payment 2 lakh."} for i in ids]})
    if prompt.startswith("Merge"):
        lines = prompt.split("NOTES:\n", 1)[1].splitlines()
        return "\n".join(lines[: max(1, len(lines) // 3)])
    return "**Section**\nThe target arranged cattle movement [W1001] [W1003, W1005] and [W99999]. Two. Three. Four."
gen = StagedReportGenerator(s, fake, progress=lambda st, d, t: None)
plan = gen.plan(recs, T)
print("format:", plan["primary_title"], "+", plan["secondary_formats"])
print("shares:", plan["scores"]["format_shares"])
print("corrections:", plan["category_corrections"])
out = gen.generate(recs, T, target_profile="Name: Test", plan=plan)
print("LLM calls:", len(calls), "| max prompt+output tokens:", max(calls), "/ num_ctx", s.llm.num_ctx)
for i, x in enumerate(out["sections"], 1): print(f"  {i}. {x['title']}")
print("unknown citations:", out["unknown_citations"])
assert max(calls) <= s.llm.num_ctx
assert out["unknown_citations"] == ["W99999"]
assert out["primary_format"] == "crossborder"
print("OK")
