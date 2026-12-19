// Query name: Inflation. Paste into a blank query's Advanced Editor (powerbi/README.md).
fnReadProcessedCsv("inflation_annual.csv", {
    {"city", type text}, {"year", Int64.Type}, {"status", type text}, {"hicp_avg_2025_100", type number},
    {"cumulative_since_2010", type number}, {"cumulative_status", type text}, {"periods", Int64.Type},
    {"is_complete", type logical}, {"source_name", type text}, {"note", type text}
})
