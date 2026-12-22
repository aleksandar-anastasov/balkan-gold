# Content licence: CC BY-NC 4.0

The code in this repository is under the MIT licence (`LICENSE`). Everything else this project made itself is under the
**Creative Commons Attribution-NonCommercial 4.0 International** licence (CC BY-NC 4.0):
https://creativecommons.org/licenses/by-nc/4.0/ (legal code: https://creativecommons.org/licenses/by-nc/4.0/legalcode).

## What the two licences cover

| Licence | Covers |
| --- | --- |
| MIT (`LICENSE`) | Code: `scripts/`, `qa/`, `powerbi/dax/` (DAX and TMDL), `powerbi/m/`, `powerbi/deneb/` (Vega-Lite specs), `powerbi/preview/*.py`, the GitHub Actions workflow |
| CC BY-NC 4.0 (this file) | The project's own content: the dashboard's charts and texts, the guides and documentation (`docs/`, `powerbi/*.md`), the previews and artwork (`powerbi/preview/*.png`, `powerbi/assets/`), and the compiled datasets in `data/processed/` and `data/curated/` (the selection, arrangement, conversions and calculations) |

**Credit:** "2DATAiL (Aleksandar Anastasov), Balkan apartments vs gold", with a link to this repository, and the original
sources of the figures you use.

**Non-commercial** means no ads, paywall, sponsorship or sale built on this content. The project itself is non-commercial.

## What stays under the publishers' terms

The figures themselves come from national statistics offices, central banks, Eurostat, the BIS and the other publishers
listed on the dashboard's Sources and licences page and in [docs/sources.md](docs/sources.md). This licence covers what
the project added, not the publishers' data: each figure stays under its publisher's own terms, and those terms come
first wherever they are stricter than CC BY-NC 4.0.

- **Raw snapshots** in `data/raw/` are copies of the publishers' files, under the publishers' terms only.
- **Deloitte Property Index figures** (All data tier, rows with Deloitte as source): non-commercial use with
  attribution, **no modification**. CC BY-NC 4.0 does not apply to them: cite them as published, credited to Deloitte.
- **Unpublished cross-checks** (for example RGZ Serbia's quarterly reports): sources whose reuse terms are unclear are
  kept in the gitignored `data/unpublished/` and are not part of this repository or of this licence.
- **Cited single figures** (All data anchors in `data/curated/anchors.csv`): one aggregate figure each, cited with its
  source and link; reuse them with that citation.

Names and logos of the publishers, and the 2DATAiL mark, are not licensed for reuse beyond the credit line.
