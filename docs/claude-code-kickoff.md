# Claude Code kickoff: source probe and first fetch scripts

Read `CLAUDE.md` first (and the global rules it points to). Then do the work below. Plan briefly, then build.

## Goal of this session

Find out, by running code, which candidate sources a script can actually fetch and parse, and build the first
fetch scripts for the ones that work. Nothing manual: every number must come from code (see CLAUDE.md).

## Step 0 — environment

- Check what Python is available on this machine (Windows PATH or WSL2). Set up a project venv and `requirements.txt`.
  Keep dependencies minimal: `requests`, `pandas`, `pdfplumber` (only if a PDF source survives the probe).
- Git identity in this folder is already set to the personal account. Commit in small steps; never commit secrets.

## Step 1 — source probe (`scripts/probe_sources.py`)

For each candidate below: request it, record HTTP status, content type, size, and whether the needed figure is present
in machine-readable form. Write the result to `qa/source_probe_<yyyy-mm-dd>.md` (one row per source: reachable?,
format, rank 1–4 per CLAUDE.md, notes). Do not build parsers yet for anything that ranks 4.

Already confirmed working (from Aleksandar's PC, 2026-12-11):
- Frankfurter v2: `https://api.frankfurter.dev/v2/rates?base=EUR&quotes=MKD,RSD,ALL,RON` and
  `https://api.frankfurter.dev/v2/rates.csv?base=EUR&quotes=XAU&providers=bnr&from=2010-01-01&group=month`
  (gold source = National Bank of Romania only; see docs/sources.md for why).

To probe:
| City | Candidate | Where to start |
| --- | --- | --- |
| All 7 BIS countries | BIS residential property prices (BG, HR, GR, MK, RO, RS, SI) | BIS data portal API / bulk CSV (data.bis.org, topic RPP); FRED mirror e.g. `https://fred.stlouisfed.org/data/QMKN628BIS` |
| Skopje | Real Estate Cadastre Agency, Register of Prices and Rents (transaction €/m² by municipality, 2015–) | `https://www.katastar.gov.mk/registar-ceni-zakupnini-nedviznostite/` — list of report PDFs; check for any structured/open-data version first |
| Belgrade | Statistical Office of Serbia, new dwellings prices (2011–) | data.stat.gov.rs tables 05010105, 05010107, 050105 |
| Sofia | NSI, average market prices of dwellings by district centre | `https://www.nsi.bg/en/statistical-data/90/304` |
| Zagreb | DZS house price index, City of Zagreb (2008–) | `https://podaci.dzs.hr/2026/en/121606` (PC-Axis series mentioned) |
| Ljubljana | GURS annual real-estate market reports (PDF), SURS index | e-prostor.gov.si annual report PDFs |
| Podgorica | MONSTAT new dwellings €/m², Podgorica, quarterly | `https://monstat.org/eng/novosti.php?id=4359` (find the underlying xlsx) |
| Tirana | Bank of Albania real-estate survey, half-yearly (2013–) | bankofalbania.org survey page (time-series tables) |
| Sarajevo | BHAS new dwellings (BiH total only); FBiH statistics institute | bhas.gov.ba release PDFs |
| Athens | Bank of Greece apartment price index by area | bankofgreece.gr statistics |
| Bucharest | INS house price index (Bucharest-Ilfov) | insse.ro / Eurostat |
| Pristina | Kosovo Agency of Statistics | askapi.rks-gov.net |

## Step 2 — first fetch script (`scripts/fetch_gold_fx.py`)

- Gold monthly (BNR via Frankfurter) and FX for MKD, RSD, ALL, RON (each from its own central bank where Frankfurter
  offers it; ECB for RON). BAM and BGN are fixed pegs (constants in `data/curated/`).
- Save each raw response untouched under `data/raw/<yyyy-mm-dd>/`, then write clean `data/processed/gold.csv` and
  `data/processed/fx.csv` with explicit dtypes.
- Sanity checks that stop the run: non-empty, no gaps in months, gold month-on-month change within ±25%, rates > 0.
- Check that the 2010 average gold price is ~€29,700/kg (matches docs/sources.md).

## Step 3 — workflow (`.github/workflows/weekly.yml`)

- Trigger: `workflow_dispatch` only for now. The weekly cron is added after a few clean manual runs.
- Runs the fetch script, commits changed files under `data/` with a clear message, fails loudly on any check.
- Least privilege: `permissions: contents: write`, nothing else. No secrets needed.

## Report back

Summarise in a few lines: which sources are reachable by script, their rank, what's blocked, and what you'd build next.
Update `docs/sources.md` statuses (proposed → tested). Ask before adding any new dependency beyond the ones above.
