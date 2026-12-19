// Query name: ApartmentPrices. Paste into a blank query's Advanced Editor (powerbi/README.md).
let
    Source = fnReadProcessedCsv("apartment_prices.csv", {
        {"city", type text}, {"price_type", type text}, {"source_role", type text}, {"price_badge", type text},
        {"is_headline", type logical}, {"status", type text}, {"period", type text},
        {"period_start", type date}, {"period_end", type date}, {"eur_per_m2", type number},
        {"is_estimated", type logical}, {"method", type text}, {"level_source", type text},
        {"index_series_key", type text}, {"index_source", type text}, {"index_value", type number},
        {"index_base_year", Int64.Type}, {"confidence_cap", type text}, {"crosses_series_break", type logical},
        {"eur_per_m2_ma4", type number}, {"eur_per_m2_year_avg", type number}, {"year_quarters", Int64.Type},
        {"display_basis", type text}, {"note", type text}
    }),
    // The dashboard shows primary lines only; cross-check rows exist to test them (contract, price badges).
    PrimaryLinesOnly = Table.SelectRows(Source, each [source_role] = "primary")
in
    PrimaryLinesOnly
