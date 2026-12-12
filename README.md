# INTEL-X 16 GB build: config, pluggable sources, staged reports

These are new files. They don't replace anything you have yet.

| File | What it does |
|---|---|
| `config.yaml` | The single editable file: data sources, LLM, embedding and report settings |
| `backend/core/app_config.py` | Loads and validates `config.yaml` (Pydantic v2). Looks for `INTELX_CONFIG`, then next to the exe or `main.py`. Named so it doesn't overwrite your existing `config.py` |
| `backend/services/phone.py` | Handles numbers with or without a country code, and works out the country from the dialing code |
| `backend/services/sources.py` | `SourceAdapter` + `SourceRegistry`. Maps any table onto the standard record fields |
| `backend/services/report_formats.py` | Typo-tolerant category matching, weighted format scoring and section planning |
| `backend/services/report_pipeline.py` | `StagedReportGenerator`: plan, batch notes, then one call per section, with a final joint summary and a citation check |
| `tests/test_pipeline.py` | Offline end-to-end test: SQLite shaped like MessageDetails, plus a fake LLM |
| `backend/services/source_admin.py` | Lists, tests, auto-maps, saves and removes databases. Ones added from the app go to `sources.d/` |
| `backend/api/sources.py` | `/api/sources` endpoints for the Data Sources page |
| `frontend/assets/js/sources.js`, `css/sources.css`, `pages/snippets/sources_page.html` | Data Sources page |
| `tests/test_sources_mysql.py` | Optional: end-to-end test against a real MySQL (creates and drops test databases) |
| `tests/test_phone.py` | Number format and country checks |
| `tools/smoke_test.py` | Checks Ollama, the ODBC driver and each database, then optionally fetches records and generates a real report with timings |
| `sql/create_osint_table.sql` | OSINT table for MSSQL |
| `SETUP-16GB.md` | Step-by-step setup for the 16 GB PC |
| `tests/test_formats.py` | Shows category matching on typos and the format chosen for sample mixes |

## Dependencies
`pip install -r requirements-16gb.txt`
On the target machine, also install **Microsoft ODBC Driver 18 for SQL Server**. It's offline-installable from the msi, so ship the msi with the package.

## Adding a database from the app (Data Sources page)
To add it to your app:
1. In `main.py`, add `from backend.api import sources as sources_api` and `app.include_router(sources_api.router)`.
2. In `index.html`, paste the three parts of `frontend/pages/snippets/sources_page.html`: the nav button, the page section and the css/js tags.
   If your pages use a different wrapper than `<section class="page" id="page-sources">`, keep the same id and use your wrapper. The script only needs `id="page-sources"`.

To add a database on the page:
1. Press **Add database**, then fill in the server and login. **List** shows the databases on that server.
2. Press **Load tables** and choose the table. The columns are read, and each INTEL-X field is matched automatically. Check the matches.
3. Press **Test connection** to see 3 sample records exactly as INTEL-X will read them. **Save** stays disabled until the test passes.

The database is saved to `sources.d/<NAME>.yaml` and takes effect immediately, with no restart. Databases added this way can be edited, switched off or removed from the page; removed files are kept in `sources.d/.removed/`.
Databases written in `config.yaml` itself are shown but are read-only on the page.
Set `admin.pin` in `config.yaml` to require a PIN before anyone can change databases.

## Adding a database by hand
Copy a block under `sources:`, set `type`, `connection`, `table` and the column map, then restart.
`get_registry().validate_all()` (in `backend.services.sources`) reports any source that can't connect or whose mapped columns don't exist. Wire it to `/api/health`.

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
- Numbers: `number_match: smart` finds a number whether or not it is stored with `+91`, `0`, `00`, spaces or dashes. Records come back with `calling_no` in `+<cc>...` form, the original in `calling_no_raw`, and `calling_country`/`called_country` filled from the dialing code. On very large tables, smart matching scans the table. If that's too slow, a DBA can add indexed computed "last 10 digits" columns, and I'll point the config at them.
- `match_last_digits: 10` matches numbers stored with or without a country code. It uses LIKE, so it's slower on large tables.
