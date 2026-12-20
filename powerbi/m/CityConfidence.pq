// Query name: CityConfidence. Paste into a blank query's Advanced Editor (powerbi/README.md).
let
    Source = fnReadProcessedCsv("city_confidence.csv", {
        {"city", type text}, {"measure", type text}, {"tier", type text}, {"status", type text},
        {"confidence", type text}, {"source_tier", type text}, {"cap", type text}, {"crosscheck", type text},
        {"recency", type text}, {"years_covered", type text}, {"rule", type text}
    }),
    // Both tiers: the measures read tier "official", or "all_data" where the All-data view has its own rating.
    BothTiers = Source
in
    BothTiers
