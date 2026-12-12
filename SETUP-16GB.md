# INTEL-X on the 16 GB GPU PC: setup from scratch

Follow these steps in order. Each one ends with a check, so you know it worked before you move on.

Commands go in **Command Prompt** (`cmd`), not PowerShell, unless a step says otherwise.
Paths assume the app lives in `C:\INTELX`. If you use a different folder, change the paths to match.

> **What this setup does and doesn't do yet:** it installs everything and tests the new pieces on their own: the MSSQL connection, number matching, format choice and staged report generation. Your existing INTEL-X pages keep running on the old code until the wiring step, which comes next. That way you can test on the GPU without breaking anything that works.

---

## Step 0. What you need

| Item | Where from |
|---|---|
| Your current INTEL-X folder (the 31b build, with your own edits) | your office PC |
| `intel-x-16gb.zip` | this project |
| Python **3.11** 64-bit installer (`python-3.11.x-amd64.exe`) | python.org |
| **Microsoft ODBC Driver 18 for SQL Server** x64 (`msodbcsql.msi`) | Microsoft Learn: "Download ODBC Driver for SQL Server" |
| SQL Server login details for the database that holds `MessageDetails` | your DBA or SSMS |

**If the PC has no internet**, download the two installers on another PC with internet and copy them across on USB. The Python packages need one extra step, covered in Step 5b.

---

## Step 1. Check the GPU

```cmd
nvidia-smi
```
**Check:** the top line shows a driver version, and the memory column shows about `16376MiB`.
Note down the **GPU name** and **driver version**. These are the specs the receiving office will ask about.

---

## Step 2. Set up Ollama for 16 GB

You already have `gemma4:e2b`, `gemma4:e4b` and `gemma4:26b`. Note that **Gemma 4 has no 12b model**: the sizes are e2b, e4b, 26b and 31b. The config is therefore set to `gemma4:26b`, with `gemma4:e4b` as the fallback.

**2a. Pull the embedding model** (needed later for the report chat):
```cmd
ollama pull embeddinggemma
ollama list
```
**Check:** the list shows `gemma4:26b`, `gemma4:e4b`, `gemma4:e2b` and `embeddinggemma`.
If the PC is offline, pull the model on a PC with internet. Then copy `%USERPROFILE%\.ollama\models` across, merging it into the same folder on this PC.

**2b. Ollama memory settings.** These let more context fit in 16 GB:
```cmd
setx OLLAMA_FLASH_ATTENTION 1
setx OLLAMA_KV_CACHE_TYPE q8_0
setx OLLAMA_NUM_PARALLEL 1
setx OLLAMA_MAX_LOADED_MODELS 2
```
Then **fully quit Ollama**: right-click the llama icon in the system tray and choose Quit. Start it again from the Start menu. The settings only take effect after a restart.

**2c. Check that 26b fits on the GPU:**
```cmd
ollama run gemma4:26b "Say hello in one line"
ollama ps
```
**Check:** the `PROCESSOR` column in `ollama ps`.
- `100% GPU`: good.
- Something like `25%/75% CPU/GPU`: the model doesn't fully fit. It still works, but it's slower. Write the numbers down. Step 9 shows how to compare it with `e4b`.

---

## Step 3. Install Python 3.11

1. Run `python-3.11.x-amd64.exe`.
2. On the first screen, **tick "Add python.exe to PATH"**, then click *Install Now*.
3. Open a **new** Command Prompt and run:
```cmd
py -3.11 --version
```
**Check:** it prints `Python 3.11.x`.

---

## Step 4. Install the SQL Server ODBC driver

1. Run `msodbcsql.msi` and accept the defaults.
2. **Check:** press Start, type **"ODBC Data Sources (64-bit)"**, open it and go to the **Drivers** tab. It should list `ODBC Driver 18 for SQL Server`.

---

## Step 5. Put the code in place

**5a. Copy the folders.**
1. Copy your current INTEL-X folder to `C:\INTELX`. This is the one with `main.py`, `backend\` and `frontend\`.
2. Unzip `intel-x-16gb.zip`. Open the `intel-x-16gb` folder inside it and copy **its contents** into `C:\INTELX`.
3. **If Windows asks to replace any file, choose "Skip these files".** None of the new files are meant to overwrite yours. They're all new names:
```
C:\INTELX\config.yaml                          NEW  - the one editable settings file
C:\INTELX\requirements-16gb.txt                NEW
C:\INTELX\SETUP-16GB.md                        NEW  - this guide
C:\INTELX\backend\core\app_config.py           NEW  - loads config.yaml
C:\INTELX\backend\services\sources.py          NEW  - pluggable databases (MSSQL/MySQL/...)
C:\INTELX\backend\services\phone.py            NEW  - number formats + country from dialing code
C:\INTELX\backend\services\report_formats.py   NEW  - category matching + report formats
C:\INTELX\backend\services\report_pipeline.py  NEW  - staged section-by-section report
C:\INTELX\sql\create_osint_table.sql           NEW
C:\INTELX\tools\smoke_test.py                  NEW
C:\INTELX\tests\*.py                           NEW
```

**5b. Create the virtual environment and install packages.**
```cmd
cd /d C:\INTELX
py -3.11 -m venv venv
venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-16gb.txt
```
`requirements.txt` is your existing file for the old app. If you don't have one, skip that line for now.
**Check:** the prompt now starts with `(venv)`. From now on, **every time you open a new Command Prompt**, run `cd /d C:\INTELX` and then `venv\Scripts\activate.bat` first.

*Offline PC:* on a PC with internet and the **same Python 3.11 64-bit**, run:
```cmd
pip download -r requirements-16gb.txt -d wheels
pip download -r requirements.txt -d wheels
```
Copy the `wheels` folder to `C:\INTELX\wheels`, then on the 16 GB PC run:
```cmd
pip install --no-index --find-links wheels -r requirements-16gb.txt
pip install --no-index --find-links wheels -r requirements.txt
```

---

## Step 6. Connect to MSSQL

> **Testing in your own office:** `config.yaml` already has your MySQL **cobra** database (`COBRA`, switched on) and the other office's MSSQL database (`MAIN`, switched off). For cobra, fill in the MySQL user/password under `COBRA`. You can add **ABC** from the new Data Sources page, or by copying the COBRA block. When you move to the other office, switch `COBRA` off and `MAIN` on.

**6a. Find your connection details in SSMS.** Open SQL Server Management Studio. The **Connect** window shows them:
- **Server name**, for example `localhost`, `PC01` or `PC01\SQLEXPRESS`
- **Authentication**: *Windows Authentication* or *SQL Server Authentication* (a user name and password)

Then run this to confirm the table exists:
```sql
SELECT TOP 5 * FROM dbo.MessageDetails;
```

**6b. Edit `C:\INTELX\config.yaml`** in Notepad. Only the `connection:` part under `sources:` needs changing:
```yaml
    connection:
      host: PC01\SQLEXPRESS        # exactly as in SSMS "Server name"
      port:                        # leave empty
      database: YourDatabaseName   # the database MessageDetails is in
      user: sa                     # SQL Server Authentication only
      password: "yourpassword"
      trusted_connection: false    # set true for Windows Authentication (user/password then ignored)
```
YAML is strict about spaces: keep the indentation exactly as it is, and never use tabs.

**6c. Category column.** `MessageDetails` has no category column. Until it's mapped, every call counts as *Unknown* and reports use the General format. When you know where the category is kept, tell me and I'll add it, whether that's a column or a separate table.

---

## Step 7. Create the OSINT table

1. In SSMS, open `C:\INTELX\sql\create_osint_table.sql`. Use *File, Open, File*.
2. In the toolbar's database drop-down, select the **same database as MessageDetails**.
3. Click **Execute**.

**Check:** in Object Explorer, under *Tables*, `dbo.OsintProfiles` appears. You may need to refresh first.

Give the receiving office this same `.sql` file, so every station has exactly the same table.

---

## Step 8. Run the checks

With `(venv)` active, in `C:\INTELX`:

**8a. Offline tests** (no database or GPU needed):
```cmd
python tests\test_phone.py
python tests\test_formats.py
python tests\test_pipeline.py
```
**Check:** each one ends with `OK`. `test_formats.py` prints tables and has no `OK` line. It's fine as long as it shows no error.

**8b. Environment check:**
```cmd
python tools\smoke_test.py
```
**Check:** every line shows `[OK]`. Each `[FAIL]` line says what's wrong. The common ones are covered in the Troubleshooting section below.

**8c. Fetch a real number** without the LLM. Pick a number you know has calls:
```cmd
python tools\smoke_test.py --number 9876543210 --from 2026-01-01 --to 2026-12-31
```
**Check:**
- The number of records looks right compared with SSMS.
- The sample lines show the raw number turning into `+91...` form, with a country name.
- A report format and its section list are printed.

You can type the number in any format, with or without `+91` or `0`.

---

## Step 9. First real report on the GPU

Open a **second** Command Prompt and run this so you can watch GPU memory:
```cmd
nvidia-smi -l 1
```

In the first window, start with a small run of 100 records:
```cmd
python tools\smoke_test.py --number 9876543210 --from 2026-01-01 --to 2026-12-31 --generate --max-records 100
```
Then run it again without `--max-records` to do the full case.

The report is written to `C:\INTELX\reports\_smoke\<number>_report.txt`. The timings are in `<number>_run.json` in the same folder.

**Write these down for each run:**

| What | Where it's shown | Good |
|---|---|---|
| Records, total minutes | end of smoke test | as long as you can accept |
| Tokens/s | end of smoke test | higher is better; compare 26b and e4b |
| Largest prompt vs num_ctx | end of smoke test | under 8192 |
| Calls cut short | end of smoke test | 0 (if not 0, raise `num_predict_section`) |
| Citations not in records | end of smoke test | none, or very few |
| `% on GPU` | end of smoke test / `ollama ps` | 100% |
| Peak GPU memory | `nvidia-smi` window | under about 15.5 GB |
| Report quality | read the .txt | compare with a 31b report for the same number |

**Things to try, one change at a time.** Edit `config.yaml`, then run again:
1. `model_notes: gemma4:e4b`. Notes are faster, and sections are still written by 26b.
2. If 26b isn't 100% on the GPU, set `num_ctx: 6144` and check whether it now fits.
3. If 26b is still too slow, set every model to `gemma4:e4b` and compare the quality.
4. `records_per_batch: 15` or `30`.

Send me the table and one report, and I'll tune the defaults.

---

## Troubleshooting

| Message | Fix |
|---|---|
| `'py' is not recognized` | Python isn't on PATH. Re-run the installer, choose *Modify*, and tick *Add to PATH* |
| `activate.bat` doesn't change the prompt | make sure you're in `C:\INTELX` and that the `venv` folder exists. Then run Step 5b again |
| `ODBC Driver 18 for SQL Server not found` | Step 4. Check it's the **x64** driver |
| `Login failed for user` | wrong user or password, or the account has no access to that database. Test the same login in SSMS |
| `SSL Provider: certificate chain not trusted` | set `trust_server_certificate: true` |
| `TCP Provider: No connection could be made` / timeout | open SQL Server Configuration Manager, go to *Protocols*, enable **TCP/IP**, then restart the SQL Server service. For a named instance, also start the **SQL Server Browser** service |
| `Invalid object name 'dbo.MessageDetails'` | wrong `database:` in config, or the schema isn't `dbo` |
| `columns not found` in the smoke test | a column name in `config.yaml` doesn't match the table. Compare it with SSMS |
| Error mentioning `text` / `ntext` on MsgText | send me the error. MsgText then needs to be read as `nvarchar(max)` |
| Ollama `model not found` | the name in config must match `ollama list` exactly |
| Very slow, `ollama ps` shows CPU/GPU split | see Step 9, items 2 and 3 |
