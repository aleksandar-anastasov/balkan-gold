# Balkan Gold

What does a 70 m² apartment cost in the Balkan capitals, measured in gold, euros and months of net salary? A Power BI dashboard covering 11 capitals from 2010 to today, refreshed weekly.

**Dashboard:** link added at launch
**Methodology:** [docs/methodology.md](docs/methodology.md) · **Sources:** [docs/sources.md](docs/sources.md)

## How the data stays current

A GitHub Actions workflow runs once a week. It fetches the gold price and exchange rates, stores the raw responses under `data/raw/`, rebuilds the clean tables in `data/processed/`, and commits them. Apartment, salary and inflation figures are fetched and parsed by the same scripts whenever their sources publish. Nothing is entered by hand. The Power BI report reads the processed CSVs directly from this repository.

## Folders

| Folder | Contents |
| --- | --- |
| `data/raw/` | Raw source snapshots in dated folders. A file is saved only when its content changed since its last saved copy. Never edited. |
| `data/curated/` | Reference tables kept in code review: source list, city definitions, fixed exchange-rate pegs. |
| `data/processed/` | Clean tables the report reads. Generated, not edited by hand. |
| `scripts/` | Fetch, build and validation scripts (Python). |
| `powerbi/` | Theme, DAX measures and Power Query (M) as text. |
| `docs/` | Methodology and sources. |
| `qa/` | Cross-check reports. |
| `linkedin/` | Launch post drafts. |

## Licence and reuse

- **Code** (scripts, QA, DAX and TMDL, Power Query, Deneb specs): MIT, see [LICENSE](LICENSE).
- **Content** (the dashboard's charts and texts, the docs, and the compiled datasets in `data/processed/` and `data/curated/`): CC BY-NC 4.0, see [LICENSE-content.md](LICENSE-content.md). Credit "2DATAiL (Aleksandar Anastasov), Balkan apartments vs gold" and the original sources; no commercial use.
- **Source data** stays under each publisher's own terms ([docs/sources.md](docs/sources.md) and the dashboard's Sources and licences page). Deloitte Property Index figures: non-commercial, no modification. Raw files in `data/raw/` are the publishers' copies.

This is an independent analysis, not financial advice.
