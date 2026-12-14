# INTEL-X 16 GB build: what changed in your project

Your folder (SPECIAL REPORT PROJECT) with the approved changes applied. Everything not listed here is untouched. The unified record keys (`eventid, source, wan_no, wan_date, ... msg_gist`) are the same, so Excel, chat, OSINT and the map keep working as before.

## Settings
| File | Change |
|---|---|
| `config.yaml` (new) | The one file to edit: databases (COBRA, LIPI, MSSQL), OSINT tables, reports folder, LLM and embedding settings. |
| `report_templates.yaml` (new) | The Nexus report templates, adapted to one target, plus your 58 categories mapped to formats. Editable. |
| `backend/core/config.py` | Takes the reports folder, Ollama address and model from config.yaml. The hardcoded DB password default is removed; put it in `.env` or config.yaml. |
| `sources.d/` (created by the app) | Databases added from the Data Sources page, one file each. |
| `config.yaml → auth:` | Where the login tables live: MySQL at your station, MSSQL on the 16 GB PC, or a SQLite file. |

## Fixes to bugs found in the old code
1. `requirements.txt` is now a valid pip file. It also adds pyodbc, pyyaml, matplotlib, geopandas, shapely and geonamescache. geopandas, shapely and geonamescache were already used by the map but were missing from the list. BGE, torch and FAISS are removed.
2. LIPI rows now really merge into the results. The old code appended to the wrong list and called a function that wasn't a method.
3. Records are sorted by `wan_date` and `call_start`. The old sort used keys that don't exist.
4. The old SQL used `calling_no/called_no/date`, which don't exist in `final_table_voip`. Every query now goes through config.yaml column names. (The Network Links page itself has since been removed; see below.)
5. Excel export: the dim gist styling is now on column 17 (gist) instead of 15.
6. The hardcoded `D:/SPECIAL REPORT PROJECT/...` paths are gone. The map image is found in the target's folder under the reports folder.
7. The DB password default is removed from source code.
8. OSINT lookups use `TOP 1` on SQL Server and `LIMIT 1` on MySQL/SQLite.
9. Also found and fixed:
   - `api/network.py` used `settings` without importing it, so **Network Links always failed with a 500 error** (page now removed).
   - OSINT photos were sent as `data: image/...`, with a stray space after `data:`.
   - Two typos in `app.js` (`contact` / `const_fields`) stopped the OSINT profile showing straight after a fetch.
   - Chat answers were saved to the history twice.
   - A new fetch left the previous target's report on the report page.
   - The sidebar "Database" light checked only the old `.env` MySQL connection. It now checks every database switched on in config.yaml.

## Records (`record_service.py`)
- `fetch_records()` reads from every source switched on in config.yaml: COBRA (MySQL), LIPI (now SQLite), MSSQL MessageDetails, and anything added later.
- Numbers match with or without +91, 0, 00, spaces or dashes.
- Each row is converted to the same unified dict as before by `to_unified()`.
- `models/call_record.py` and `models/lipi_record.py` are no longer used for fetching. They are left in place.

## Report (`report_service.py`, `report_pipeline.py`, `report_formats.py`)
- **Topic by topic:** one LLM call per section. Every prompt stays under 8K tokens: the largest in testing was about 4,900 tokens plus the answer.
- **Routing (Nexus):**
  - Categories are matched with typo tolerance and weighted by your stars.
  - A format with ≥ 50% of the weighted calls becomes the primary format; otherwise the general format is used.
  - Formats with ≥ 25% add their focus sections.
  - Terror and radical calls always get a PRIORITY FLAG section.
  - Calls outside the chosen themes get an OTHER ACTIVITY section.
- **Formats:** Nexus general, crossborder, situational, radical, political, military and terror. Three new ones were added for your categories: espionage, financial and strategic.
- **Sections:**
  - Executive Summary (written last, placed first).
  - Initial Intercept (from INTEL-X).
  - The format's own sections.
  - Key Persons table.
  - Chronology table.
  - Assessment & Conclusion with threat level.
  - Suggested Steps (from INTEL-X).
- **Citations:** records are cited as `[WAN CEC-KOL 0382/09]`. Any reference that matches no record is logged and stored in the analytics file.
- **Word file:**
  - Saved as `reports\YYYYMMDD\<target>_HHMMSS.docx`. The day's folder is created when it doesn't exist.
  - Tables, sub-headings, bullets and bold now render properly in Word.
  - The section-title regex accepts `( ) & -`.
  - The 1-hop network diagram is added on the last page.
- **PDF:** made next to the .docx through Microsoft Word (`docx2pdf`) or LibreOffice, whichever is installed. A ⬇ PDF button appears when it exists.
- **Reports folder:** `paths.reports_dir` in config.yaml. The default is `./reports` next to config.yaml, and it is created if missing.

## Network diagrams (`network_diagram_service.py`, new)
- **Same look as Nexus:**
  - The target is in the centre and contacts sit on a ring around it.
  - Line colour shows direction, and each line is labelled "N calls / out X | in Y".
  - Dashed lines join contacts who called each other.
- **1 hop:** drawn automatically after every report. It is shown under the report and added to the Word and PDF files.
- **2 or 3 hops:** drawn from the new **Network & OSINT** page. You can filter by category.

## OSINT
- `config.yaml → osint: tables:` lists every OSINT table: the source, the table name, and on/off.
- Reports and contact tables search all enabled tables. Matching is on the last 10 digits of Phone_no or Alt_no.
- **OSINT search** on the Network & OSINT page: enter a number, name or email. Every match shows as a bio card with the photo on the left and the details on the right.
- `sql/create_osint_table.sql`: the MSSQL table, the same as cobra's `osint_table` plus `Phone_Key`.

## Chat (`rag_service.py`, `llm_service.py`)
- Embeddings now use **EmbeddingGemma through Ollama**, searched with numpy. There is no FAISS, torch or sentence-transformers any more.
- Model, context size and timeouts come from config.yaml. The hardcoded 32768 and 31b are gone.

## Data Sources page (new)
- Add, test, edit, switch off and remove databases (MSSQL, MySQL, PostgreSQL, **SQLite**) without touching code.
- SQLite files are opened read-only.

## Removed
- **DB Analyst page** (Text-to-SQL): page, `api/db_chat.py`, `db_chat_service.py`, `dbchat.js`. Only the follow-up chat on the report page remains.
- **Network Links page** (multi-number, Linkon Excel): page, `network_service.py`, `network.js`, the `/api/network/analyse` and `/export-csv` endpoints. The Linkon image is no longer shown or put in Word. Network diagrams are drawn only with matplotlib (Nexus style).
- `/api/sessions`: it listed every account's targets.

## Logins and roles (new: `backend/core/auth.py`, `api/auth.py`, `auth.js`)
| Role | Can |
|---|---|
| viewer | All Reports (read report, network, map; download Word/PDF), Network & OSINT page |
| user | everything a viewer can, plus Fetch, Call Records, generate reports, chat, map, Excel, History |
| admin | everything a user can, plus Data Sources and Users pages |
- The server checks every request; hidden buttons are only cosmetic.
- Tables `intelx_users`, `intelx_auth_tokens`, `intelx_reports` go in the database under `config.yaml → auth: store:` (MySQL, MSSQL, PostgreSQL or SQLite). They are created at start-up, or by `sql/create_auth_tables_mysql.sql` / `_mssql.sql`.
- Passwords are stored as PBKDF2-SHA256 hashes. A login lasts `auth.session_hours` (12 h).
- First start with no users: the login screen creates the admin. The admin adds the others on the **Users** page (role, reset password, switch off). The last active admin can't be removed.

## History and All Reports (new: `report_store.py`, `api/saved_reports.py`, `myreports.js`, `allreports.js`)
- **History** (users and admins): your own fetches and reports, like a chatbot's chat list. Open one to carry on: generate, read, chat (the earlier chat comes back), map, Excel. Only the account that made a report can change it. A report still generating shows live and opens when done; one cut off by a restart shows as failed.
- **All Reports** (everyone): every finished report, newest first, sortable by any column. A target reported again appears again; older reports stay. **View** shows the report, map and 1-hop network on the page, read-only.
- Records and results are saved beside the reports (`<target>/reports/<id>_records.json`, `<id>_result.json`), so everything reopens after a restart.

## Report page figures
- Top contact counts only the other party (the target used to be its own top contact). Numbers are merged on the last 10 digits.
- New "Contacts" card. Total records shows the split per database. Countries and languages are counted in full (they stopped at 10).
- The header shows the real models from config.yaml, the period, and **how long the report took**. "BGE-Large" and "Gemma 4" labels are gone.
- Contact table: each database is shown by its own name (MAIN used to be labelled COBRA).
- While a report is written, the page shows the real stage (notes 3/5, sections 7/12, Word) and a timer.

## Look and motion (`fx.css`, `fx.js`, `auth.css`; colours unchanged)
- Moving grid, drifting light and a slow radar sweep in the background. Glass sidebar and cards.
- Pages slide in, their parts follow one after another; tables and stat cards cascade; numbers count up; maps and diagrams fade in sharp.
- A glowing marker glides to the active page in the sidebar. Buttons have a light sweep and ripple. A thin progress bar runs at the top while the server works.
- Turned off automatically if Windows "Animation effects" is off. Removing `fx.js` and `fx.css` returns the old look without breaking anything.
