// Query name: Fx. Paste into a blank query's Advanced Editor (powerbi/README.md).
fnReadProcessedCsv("fx.csv", {
    {"period_type", type text}, {"period_start", type date}, {"period_end", type date}, {"value_date", type date},
    {"currency", type text}, {"units_per_eur", type number}, {"observations", Int64.Type},
    {"is_complete", type logical}, {"is_fixed_peg", type logical}, {"source_name", type text},
    {"source_url", type text}
})
