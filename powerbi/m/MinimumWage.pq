// Query name: MinimumWage. Paste into a blank query's Advanced Editor (powerbi/README.md).
fnReadProcessedCsv("minimum_wage_annual.csv", {
    {"city", type text}, {"year", Int64.Type}, {"status", type text}, {"gross_eur", type number},
    {"net_eur", type number}, {"net_status", type text}, {"periods", Int64.Type}, {"is_complete", type logical},
    {"is_calculated", type logical}, {"source_name", type text}, {"note", type text}
})
