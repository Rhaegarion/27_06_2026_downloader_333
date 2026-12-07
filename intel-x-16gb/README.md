# INTEL-X 16 GB build: config, pluggable sources, staged reports

These are new files. They don't replace anything you have yet.

| File | What it does |
|---|---|
| `config.yaml` | The single editable file: data sources, LLM, embedding and report settings |
| `backend/core/config.py` | Loads and validates `config.yaml` (Pydantic v2). Looks for `INTELX_CONFIG`, then next to the exe or `main.py` |
| `backend/services/sources.py` | `SourceAdapter` + `SourceRegistry`. Maps any table onto the standard record fields |
| `backend/services/report_formats.py` | Typo-tolerant category matching, weighted format scoring and section planning |
| `backend/services/report_pipeline.py` | `StagedReportGenerator`: plan, batch notes, then one call per section, with a final joint summary and a citation check |
| `tests/test_pipeline.py` | Offline end-to-end test: SQLite shaped like MessageDetails, plus a fake LLM |
| `tests/test_formats.py` | Shows category matching on typos and the format chosen for sample mixes |

## Dependencies
`pip install sqlalchemy pyodbc pyyaml pydantic requests`
On the target machine, also install **Microsoft ODBC Driver 18 for SQL Server**. It's offline-installable from the msi, so ship the msi with the package.

## Adding a database
Copy a block under `sources:`, set `type`, `connection`, `table` and the column map, then restart.
`get_registry().validate_all()` reports any source that can't connect or whose mapped columns don't exist. Wire it to `/api/health`.

## Wiring it in (once your MSSQL schema is mapped)
- `record_service.fetch_records()` -> `get_registry().fetch_all(number, start, end)["records"]`
  The records are the same unified dicts as before, with `source` set to the config `name`.
- `network_service` neighbour lookup -> `get_registry().contacts_of(numbers)`
- `db_chat_service` `TABLE_SCHEMA` -> join `a.schema_for_llm()` for `get_registry().for_capability("db_analyst")`
- `report_service.generate_report()` ->
  ```python
  gen = StagedReportGenerator(settings, progress=cb)   # or generate_fn=your llm_service wrapper
  plan = gen.plan(records, target)   # instant, no LLM: show plan["primary_title"] in the UI
  out = gen.generate(records, target, target_profile=profile_text, plan=plan)
  report_text = out["report_text"]   # "N. TITLE" headers, so _generate_docx() works unchanged
  out["unknown_citations"]           # Wan Nos the model cited that are not in the records
  out["category_corrections"]        # e.g. {"Cattle smugling": "Cattle Smuggling"}
  ```

## How the report format is chosen
1. Each call's category is matched to `report.categories`. Matching ignores case, `*`, punctuation and `&`/`and`, and accepts close misspellings (`fuzzy_threshold`) and `aliases`. A cell like "Smuggling, Narcotics" counts toward both categories.
2. Score = calls x category `weight`. Starred categories have weight 2.0, Miscellaneous 0.5, and Unknown or unmatched 0.3.
3. The specific format with the highest score becomes primary if it has at least 25% of the total score. Otherwise the General format is used.
4. Other formats with at least 15% of the score add their first two sections.
5. The report is assembled as: Joint Summary, Initial Intercept, the primary format's sections, any secondary sections, Key Associates and Contact Network, Conclusion, and Suggested Steps. Each section is written in its own LLM call, using only the notes from that section's categories.

There are seven formats: Terrorism/Militancy, Espionage/Hostile Intelligence, Defence/Strategic Weapons/Technology, Cross-Border Smuggling/Trafficking, Financial/Organised Crime, Political/Diplomatic/Internal Security and General. Categories, formats, sections and guidance are all editable in `config.yaml`.

## Notes
- `MessageDetails` has no category column. Map `category:` once its location is known.
- `match_last_digits: 10` matches numbers stored with or without a country code. It uses LIKE, so it's slower on large tables.
