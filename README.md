# Balkan Gold

What does a 70 m² apartment cost in the Balkan capitals, measured in gold, euros and months of net salary? A Power BI dashboard covering 11 capitals from 2010 to today, refreshed weekly.

**Dashboard:** link added at launch
**Methodology:** [docs/methodology.md](docs/methodology.md) · **Sources:** [docs/sources.md](docs/sources.md)

## How the data stays current

A GitHub Actions workflow runs once a week. It fetches the gold price and exchange rates, stores the raw responses under `data/raw/`, rebuilds the clean tables in `data/processed/`, and commits them. Apartment, salary and inflation figures are added to `data/curated/` when their sources publish. The Power BI report reads the processed CSVs directly from this repository.

## Folders

| Folder | Contents |
| --- | --- |
| `data/raw/` | Raw source snapshots, one dated folder per run. Never edited. |
| `data/curated/` | Hand-checked figures with source, link, date and confidence on every row. |
| `data/processed/` | Clean tables the report reads. Generated, not edited by hand. |
| `scripts/` | Fetch, build and validation scripts (Python). |
| `powerbi/` | Theme, DAX measures and Power Query (M) as text. |
| `docs/` | Methodology and sources. |
| `qa/` | Cross-check reports. |
| `linkedin/` | Launch post drafts. |

This is an independent analysis, not financial advice.
