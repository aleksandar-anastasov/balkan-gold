// Query name: Salaries. Paste into a blank query's Advanced Editor (powerbi/README.md).
fnReadProcessedCsv("salaries_annual.csv", {
    {"city", type text}, {"year", Int64.Type}, {"status", type text}, {"net_wage_eur", type number},
    {"periods", Int64.Type}, {"is_complete", type logical}, {"basis", type text},
    {"basis_start", type text}, {"basis_end", type text}, {"is_break", type logical},
    {"is_calculated", type logical}, {"is_model", type logical}, {"is_reconstructed", type logical},
    {"source_name", type text}, {"note", type text}
})
