import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.core.app_config import load_settings
from backend.services.report_formats import CategoryMatcher, tag_records, score_formats, choose_plan
s = load_settings(Path(__file__).resolve().parents[1] / "config.yaml")
m = CategoryMatcher(s.report)
cases = ["Hawala*", "hawalla", "HAWALA ", "Cattle smugling", "Arms and Ammunition", "Arms & Ammunitions",
         "Fake currancy", "Passport and Visa", "passport/visa", "Commn. Technology", "Communication Tech",
         "Illegal Border Xing", "Illegal Crossing", "Terrorist Activities", "Terror", "ISI", "ISIS", "IS",
         "Pak Political", "Situation Rpt", "Sitrep", "Narcotic", "Visit.", "Miscellenous", "Defense",
         "Rohinga", "Smuggling, Narcotics", "Weather", "", None, "Activity Suspicious", "Nuclear Weapon"]
for c in cases:
    print(f"{str(c)!r:26} -> {m.split_and_match(c)}  {m.match(c or '')[1]:.2f}")

def run(mix):
    recs = [{"category": c} for c, n in mix.items() for _ in range(n)]
    tag_records(recs, m); sc = score_formats(recs, m); p = choose_plan(sc, m)
    print("\n", mix, "\n  shares:", sc["format_shares"], "\n  ->", p["primary_title"], "+", p["secondary_formats"])
    for b in p["body"]: print("     ", b["kind"][:4], b["title"], b["categories"][:4])
run({"Cattle Smuggling*": 40, "Hawala": 15, "Miscellaneous": 60, "Business": 10})
run({"Miscellaneous": 80, "Unknown": 40, "Meeting": 10})
run({"Political": 10, "ISI": 12, "Defence": 9, "Diplomatic": 8, "Weather": 30})
run({"Terrorist Activity": 5, "ISIS": 3, "Arms & Ammunitions": 6, "Business": 20, "Suspicious activity": 6})
