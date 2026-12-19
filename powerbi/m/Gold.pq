// Query name: Gold. Paste into a blank query's Advanced Editor (powerbi/README.md).
fnReadProcessedCsv("gold.csv", {
    {"period_type", type text}, {"period_start", type date}, {"period_end", type date}, {"value_date", type date},
    {"eur_per_troy_oz", type number}, {"eur_per_kg", type number}, {"observations", Int64.Type},
    {"is_complete", type logical}, {"source_name", type text}, {"source_url", type text}
})
