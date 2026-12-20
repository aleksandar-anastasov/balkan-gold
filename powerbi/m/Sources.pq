// Query name: Sources. Paste into a blank query's Advanced Editor (powerbi/README.md).
// One row per publisher and tier, built by the pipeline (scripts/build_sources.py): uses, cities and reuse terms.
let
    Source = fnReadProcessedCsv("sources.csv", {
        {"sort_order", Int64.Type}, {"publisher", type text}, {"tier", type text}, {"publisher_url", type text},
        {"used_for", type text}, {"cities", type text}, {"reuse_terms", type text}, {"reuse_short", type text},
        {"terms_url", type text}, {"source_names", type text}
    }),
    // Page A5 lists the sources of shown values: Official tier, not cross-check-only publishers.
    ShownSourcesOnly = Table.SelectRows(Source, each [tier] = "official" and [used_for] <> "price cross-check")
in
    ShownSourcesOnly
