// Query name: CityConfidence. Paste into a blank query's Advanced Editor (powerbi/README.md).
fnReadProcessedCsv("city_confidence.csv", {
    {"city", type text}, {"measure", type text}, {"status", type text}, {"confidence", type text},
    {"source_tier", type text}, {"cap", type text}, {"crosscheck", type text}, {"recency", type text},
    {"years_covered", type text}, {"rule", type text}
})
