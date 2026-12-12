"""
Optional test against a real MySQL/MariaDB (skips if none is reachable).
Creates two throwaway databases, intelx_test_cobra and intelx_test_abc, then:
  - reads one through config, the other added through the Data Sources API
  - checks number matching across formats, auto column mapping, save/toggle/remove
Set INTELX_TEST_MYSQL="user:password@host:port" (default root with no password@localhost:3306).
"""
import os, shutil, sys, tempfile, textwrap
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

cred = os.environ.get("INTELX_TEST_MYSQL", "ix:ixpw@localhost:3306")
userpw, hostport = cred.rsplit("@", 1)
user, pw = (userpw.split(":", 1) + [""])[:2]
host, port = (hostport.split(":") + ["3306"])[:2]

import mysql.connector
try:
    cn = mysql.connector.connect(user=user, password=pw, host=host, port=int(port))
except Exception as e:
    print("SKIP: no MySQL reachable:", e); sys.exit(0)
cur = cn.cursor()
for db in ("intelx_test_cobra", "intelx_test_abc"):
    cur.execute(f"DROP DATABASE IF EXISTS {db}"); cur.execute(f"CREATE DATABASE {db}")
cur.execute("""CREATE TABLE intelx_test_cobra.final_table_voip (EventId INT PRIMARY KEY AUTO_INCREMENT,
  Wan_No VARCHAR(10), Wan_Date DATETIME, Start_Time VARCHAR(20), End_Time VARCHAR(20), Duration VARCHAR(20),
  Clg_No VARCHAR(40), Cld_No VARCHAR(40), Clg_Pty VARCHAR(100), Cld_Pty VARCHAR(100), Clg_Country VARCHAR(50),
  Cld_Country VARCHAR(50), Language VARCHAR(50), msg_Subject VARCHAR(200), msg_Gist TEXT, Category VARCHAR(80))""")
cur.execute("""CREATE TABLE intelx_test_abc.records (id INT PRIMARY KEY AUTO_INCREMENT, file_name VARCHAR(50),
  call_date DATETIME, a_party VARCHAR(40), b_party VARCHAR(40), duration INT, gist TEXT, category VARCHAR(80))""")
fmts = ["+919876543210", "919876543210", "09876543210", "98765 43210", "+91-98765-43210"]
for i in range(50):
    t = fmts[i % 5]; o = f"+8801700000{i % 7:03d}"
    a, b = (t, o) if i % 2 else (o, t)
    cur.execute("INSERT INTO intelx_test_cobra.final_table_voip (Wan_No,Wan_Date,Start_Time,Clg_No,Cld_No,"
                "Clg_Country,Cld_Country,msg_Gist,Category) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (f"W{i}", f"2026-05-{1 + i % 28:02d} 10:00:00", "10:00:00", a, b, "", "", "cattle across river", "Cattle smuggling*"))
for i in range(20):
    cur.execute("INSERT INTO intelx_test_abc.records (file_name,call_date,a_party,b_party,duration,gist,category) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (f"F{i}.wav", f"2026-06-{1 + i:02d} 12:00:00", "9876543210", f"00971501234{i:03d}", 60, "hawala 2 lakh", "Hawala"))
cn.commit(); cn.close()

# isolated config folder
work = Path(tempfile.mkdtemp())
cfg = (ROOT / "config.yaml").read_text(encoding="utf-8")
cfg = cfg.replace("database: cobra", "database: intelx_test_cobra", 1)
cfg = cfg.replace("      user: root\n      password: \"\"", f"      user: {user}\n      password: \"{pw}\"", 1)
cfg = cfg.replace("      port: 3306", f"      port: {port}", 1).replace("      host: localhost\n      port", f"      host: {host}\n      port", 1)
cfg = cfg.replace('  pin: ""', '  pin: "4321"')
(work / "config.yaml").write_text(cfg, encoding="utf-8")
os.environ["INTELX_CONFIG"] = str(work / "config.yaml")

from backend.core import app_config
app_config.reload_settings()
from backend.services.sources import get_registry
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.api import sources as sources_api

reg = get_registry()
print("validate:", [(v["name"], v["ok"], v["missing_columns"], v["error"]) for v in reg.validate_all()])
res = reg.fetch_all("+91 98765-43210", date(2026, 1, 1), date(2026, 12, 31))
print("COBRA records:", len(res["records"]), res["errors"])
assert len(res["records"]) == 50, "all number formats must match in MySQL"
r0 = res["records"][0]
print("  sample:", r0["calling_no_raw"], "->", r0["calling_no"], r0["calling_country"], "|", r0["called_no"], r0["called_country"])
c = reg.contacts_of(["9876543210"])["9876543210"]
assert len(c) == 7, c

app = FastAPI(); app.include_router(sources_api.router); cl = TestClient(app)
H = {"X-Admin-Pin": "4321"}
L = cl.get("/api/sources").json()
print("list:", [(s["name"], s["editable"], (s.get("status") or {}).get("ok")) for s in L["sources"]], "pin:", L["pin_required"])
conn = {"host": host, "port": int(port), "user": user, "password": pw}
assert cl.post("/api/sources/databases", json={"type": "mysql", "connection": conn}).status_code == 403
dbs = cl.post("/api/sources/databases", json={"type": "mysql", "connection": conn}, headers=H).json()["databases"]
assert "intelx_test_abc" in dbs
conn["database"] = "intelx_test_abc"
tables = cl.post("/api/sources/tables", json={"type": "mysql", "connection": conn}, headers=H).json()["tables"]
print("tables:", tables)
cols = cl.post("/api/sources/columns", json={"type": "mysql", "connection": conn, "table": "records"}, headers=H).json()
print("suggested mapping:", cols["suggested"])
assert cols["suggested"]["calling_no"] == "a_party" and cols["suggested"]["called_no"] == "b_party"
assert cols["suggested"]["date"] == "call_date"
spec = {"name": "ABC", "type": "mysql", "connection": conn, "table": "records", "columns": cols["suggested"],
        "use_in": ["fetch", "network"]}
t = cl.post("/api/sources/test", json=spec, headers=H).json()
print("test:", t["ok"], t["sample"][0]["calling_no"], t["sample"][0]["called_no"], t["sample"][0]["called_country"])
bad = cl.post("/api/sources/test", json={**spec, "columns": {**cols["suggested"], "gist": "nope"}}, headers=H).json()
assert not bad["ok"] and bad["missing_columns"], bad
dup = cl.post("/api/sources", json={**spec, "name": "cobra"}, headers=H)
assert dup.status_code == 400 and "already exists" in dup.json()["detail"], dup.text
sv = cl.post("/api/sources", json=spec, headers=H).json()
print("saved:", sv["file"]); print(textwrap.indent(Path(sv["file"]).read_text(), "    | "))
res = get_registry().fetch_all("9876543210", date(2026, 1, 1), date(2026, 12, 31))
print("after save:", {s: sum(1 for r in res["records"] if r["source"] == s) for s in ("COBRA", "ABC")})
assert sum(1 for r in res["records"] if r["source"] == "ABC") == 20
L = cl.get("/api/sources").json()
abc = next(s for s in L["sources"] if s["name"] == "ABC")
assert abc["connection"]["password"] in ("", "********") and abc["editable"]
# edit with masked password + rename
ed = cl.post("/api/sources", json={**abc, "name": "ABC_LIVE", "original_name": "ABC"}, headers=H)
assert ed.status_code == 200, ed.text
assert {s["name"] for s in cl.get("/api/sources?status=false").json()["sources"]} == {"COBRA", "MAIN", "ABC_LIVE"}
assert cl.post("/api/sources/ABC_LIVE/enabled", json={"enabled": False}, headers=H).status_code == 200
res = get_registry().fetch_all("9876543210", date(2026, 1, 1), date(2026, 12, 31))
assert all(r["source"] == "COBRA" for r in res["records"])
assert cl.post("/api/sources/COBRA/enabled", json={"enabled": False}, headers=H).status_code == 400
assert cl.delete("/api/sources/ABC_LIVE", headers=H).status_code == 200
print("removed files kept in:", [p.name for p in (work / "sources.d" / ".removed").iterdir()])
(work / "sources.d" / "broken.yaml").write_text("name: X\ntype: oracle\n")
print("broken file reported:", cl.post("/api/sources/reload", headers=H).json()["load_errors"][0][:80])
shutil.rmtree(work)
print("OK")
