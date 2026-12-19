"""
INTEL-X 16 GB smoke test. Run from the INTEL-X folder with the venv active:

    python tools/smoke_test.py                                  # checks only
    python tools/smoke_test.py --number 9876543210 --from 2026-01-01 --to 2026-12-31
    python tools/smoke_test.py --number 9876543210 --from 2026-01-01 --to 2026-12-31 --generate

Checks: Python packages, ODBC driver, Ollama + models, every data source,
then (optionally) fetches records, shows the chosen report format, and
generates a full report with timings. Output goes to reports/_smoke/.
"""
import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def ok(msg):   print(f"  [OK]   {msg}")
def bad(msg):  print(f"  [FAIL] {msg}")
def info(msg): print(f"         {msg}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--number")
    ap.add_argument("--from", dest="date_from")
    ap.add_argument("--to", dest="date_to")
    ap.add_argument("--generate", action="store_true", help="also write a full report")
    ap.add_argument("--max-records", type=int, default=0, help="limit records for a quick run")
    a = ap.parse_args()
    failures = 0

    print("\n1. Python and packages")
    info(f"Python {sys.version.split()[0]} at {sys.executable}")
    for mod in ("sqlalchemy", "pyodbc", "yaml", "pydantic", "requests"):
        try:
            __import__(mod); ok(mod)
        except Exception as e:  # noqa: BLE001
            bad(f"{mod}: {e}"); failures += 1

    print("\n2. config.yaml")
    from backend.core.app_config import config_path, load_settings
    try:
        s = load_settings()
        ok(f"loaded {config_path()}")
    except Exception as e:  # noqa: BLE001
        bad(f"{config_path()}: {e}"); return 1

    print("\n3. ODBC driver")
    try:
        import pyodbc
        drivers = pyodbc.drivers()
        for src in s.enabled_sources():
            if src.type == "mssql":
                if src.connection.driver in drivers:
                    ok(f"{src.name}: '{src.connection.driver}' installed")
                else:
                    bad(f"{src.name}: '{src.connection.driver}' not found. Installed: {drivers}")
                    failures += 1
    except Exception as e:  # noqa: BLE001
        bad(f"pyodbc: {e}"); failures += 1

    print("\n4. Ollama")
    import requests
    try:
        tags = requests.get(f"{s.llm.base_url}/api/tags", timeout=10).json()
        have = {m["name"] for m in tags.get("models", [])}
        ok(f"reachable at {s.llm.base_url}; models: {', '.join(sorted(have)) or '(none)'}")
        for m in sorted({s.llm.model_report, s.llm.model_notes, s.llm.model_chat,
                         s.llm.model_sql, s.embedding.model}):
            norm = m if ":" in m else m + ":latest"
            (ok if norm in have or m in have else bad)(f"model {m}")
            if norm not in have and m not in have:
                failures += 1
    except Exception as e:  # noqa: BLE001
        bad(f"Ollama not reachable at {s.llm.base_url}: {e}"); failures += 1

    print("\n5. Data sources")
    from backend.services.sources import SourceRegistry
    reg = SourceRegistry(s)
    for st in reg.validate_all():
        if st["ok"]:
            ok(f"{st['name']} ({st['type']}) table {st['table']}")
        else:
            bad(f"{st['name']} ({st['type']}) table {st['table']}")
            if st["missing_columns"]:
                info(f"columns not found (config field -> column): {st['missing_columns']}")
            if st["error"]:
                info(st["error"][:500])
            failures += 1

    if not a.number:
        print(f"\nChecks finished with {failures} problem(s).")
        return 1 if failures else 0

    print(f"\n6. Fetch {a.number} {a.date_from} to {a.date_to}")
    t0 = time.time()
    res = reg.fetch_all(a.number, date.fromisoformat(a.date_from), date.fromisoformat(a.date_to))
    recs = res["records"]
    if a.max_records:
        recs = recs[: a.max_records]
    ok(f"{len(recs)} records in {time.time() - t0:.1f}s; errors: {res['errors'] or 'none'}")
    for r in recs[:3]:
        info(f"{r.get('wan_no')} {r.get('date')} {r.get('calling_no_raw')} -> {r.get('calling_no')} "
             f"({r.get('calling_country')}) | {r.get('called_no_raw')} -> {r.get('called_no')} "
             f"({r.get('called_country')})")
    if not recs:
        return 1

    print("\n7. Report format")
    from backend.services.report_pipeline import StagedReportGenerator, make_ollama_generate
    stats = []
    stage_now = ["notes"]
    gen_fn = make_ollama_generate(s, on_stats=lambda x: stats.append({**x, "stage": stage_now[0]}))
    t_call = [time.time()]

    def progress(stage, done, total):
        stage_now[0] = stage
        print(f"         {stage}: {done}/{total}  ({time.time() - t_call[0]:.0f}s elapsed)", flush=True)

    gen = StagedReportGenerator(s, gen_fn, progress)
    plan = gen.plan(recs, a.number)
    ok(f"primary: {plan['primary_title']}; secondary: {plan['secondary_formats'] or 'none'}")
    info(f"format shares: {plan['scores']['format_shares']}")
    info(f"top categories: {dict(list(plan['scores']['category_counts'].items())[:8])}")
    if plan["category_corrections"]:
        info(f"category names auto-matched: {plan['category_corrections']}")
    for i, sec in enumerate(plan["body"], 1):   # the summary is already the first entry
        info(f"{i}. {sec['title']}  [{sec['kind']}]")

    out_dir = ROOT / s.paths.reports_dir / "_smoke"
    out_dir.mkdir(parents=True, exist_ok=True)
    if not a.generate:
        return 1 if failures else 0

    print("\n8. Generate report (watch `nvidia-smi -l 1` and `ollama ps` in another window)")
    t_call[0] = time.time()
    out = gen.generate(recs, a.number, plan=plan)
    total = time.time() - t_call[0]
    tag = "".join(ch for ch in a.number if ch.isdigit())
    (out_dir / f"{tag}_report.txt").write_text(out["report_text"], encoding="utf-8")
    (out_dir / f"{tag}_run.json").write_text(json.dumps({
        "records": len(recs), "seconds": round(total, 1), "llm_calls": len(stats),
        "primary_format": out["primary_format"], "secondary_formats": out["secondary_formats"],
        "unknown_citations": out["unknown_citations"], "calls": stats,
    }, indent=2, default=str), encoding="utf-8")
    toks = sum((x.get("eval_count") or 0) for x in stats)
    secs = sum((x.get("eval_duration") or 0) for x in stats) / 1e9
    max_prompt = max((x.get("prompt_eval_count") or 0) for x in stats) if stats else 0
    cut = sum(1 for x in stats if x.get("done_reason") == "length")
    print("\n         per call:  #  stage      prompt  written  seconds  cut")
    for i, x in enumerate(stats, 1):
        print(f"                  {i:>2}  {x.get('stage', ''):<9} {x.get('prompt_eval_count') or 0:>6}  "
              f"{x.get('eval_count') or 0:>7}  {(x.get('total_duration') or 0) / 1e9:>7.0f}  "
              f"{'CUT' if x.get('done_reason') == 'length' else ''}")
    by_stage = {}
    for x in stats:
        b = by_stage.setdefault(x.get("stage", ""), [0, 0.0])
        b[0] += 1
        b[1] += (x.get("total_duration") or 0) / 1e9
    info("time by stage: " + ", ".join(f"{k} {n} calls {t / 60:.1f} min" for k, (n, t) in by_stage.items()))
    ok(f"report written: {out_dir / (tag + '_report.txt')}")
    info(f"{len(recs)} records, {len(stats)} LLM calls, {total / 60:.1f} min total")
    info(f"generation speed {toks / secs:.1f} tokens/s" if secs else "no timing data")
    info(f"largest prompt {max_prompt} tokens of num_ctx {s.llm.num_ctx}")
    (bad if cut else ok)(f"{cut} call(s) hit num_predict and were cut short")
    (bad if out["unknown_citations"] else ok)(
        f"citations not in records: {out['unknown_citations'] or 'none'}")
    try:
        ps = requests.get(f"{s.llm.base_url}/api/ps", timeout=10).json()
        for m in ps.get("models", []):
            size, vram = m.get("size") or 0, m.get("size_vram") or 0
            pct = 100 * vram / size if size else 0
            (ok if pct > 99 else bad)(f"{m['name']}: {vram / 2**30:.1f} GB of {size / 2**30:.1f} GB on GPU ({pct:.0f}%)")
    except Exception:  # noqa: BLE001
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
