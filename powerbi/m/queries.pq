// Balkan Gold: Power Query M for every file in docs/data-contract.md.
// One block per query: create a Blank Query with the name after "Query:" and paste the block into the
// Advanced Editor. BaseUrl is a text parameter (Manage Parameters > New, Type Text, Required).
// Web.Contents keeps the base URL static and passes the file as RelativePath, so the Power BI Service can
// refresh it on a schedule (a fully dynamic URL cannot be refreshed there).


// ---- Query: BaseUrl (parameter) ------------------------------------------------------------------------
"https://raw.githubusercontent.com/aleksandar-anastasov/balkan-gold/main/data/processed/"
    meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]


// ---- Query: fnReadProcessedCsv ---------------------------------------------------------------------------
// Reads one processed CSV and types it per the contract.
// Empty fields become null before typing (contract: a missing value is null, never 0).
// Table.SelectColumns fails the refresh when the file lacks a contract column, instead of loading a blank.
(fileName as text, columnTypes as list) as table =>
let
    Source = Csv.Document(
        Web.Contents(BaseUrl, [RelativePath = fileName]),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    ContractColumns = List.Transform(columnTypes, each _{0}),
    SelectedContractColumns = Table.SelectColumns(PromotedHeaders, ContractColumns),
    EmptyAsNull = Table.ReplaceValue(
        SelectedContractColumns, "", null, Replacer.ReplaceValue, ContractColumns
    ),
    // en-US: decimal point, yyyy-mm-dd dates, True/False booleans as written by the pipeline.
    Typed = Table.TransformColumnTypes(EmptyAsNull, columnTypes, "en-US")
in
    Typed


// ---- Query: ApartmentPrices (fact) -----------------------------------------------------------------------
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


// ---- Query: Gold (fact) ----------------------------------------------------------------------------------
fnReadProcessedCsv("gold.csv", {
    {"period_type", type text}, {"period_start", type date}, {"period_end", type date}, {"value_date", type date},
    {"eur_per_troy_oz", type number}, {"eur_per_kg", type number}, {"observations", Int64.Type},
    {"is_complete", type logical}, {"source_name", type text}, {"source_url", type text}
})


// ---- Query: Fx (fact, reference only) --------------------------------------------------------------------
fnReadProcessedCsv("fx.csv", {
    {"period_type", type text}, {"period_start", type date}, {"period_end", type date}, {"value_date", type date},
    {"currency", type text}, {"units_per_eur", type number}, {"observations", Int64.Type},
    {"is_complete", type logical}, {"is_fixed_peg", type logical}, {"source_name", type text},
    {"source_url", type text}
})


// ---- Query: Salaries (fact) ------------------------------------------------------------------------------
fnReadProcessedCsv("salaries_annual.csv", {
    {"city", type text}, {"year", Int64.Type}, {"status", type text}, {"net_wage_eur", type number},
    {"periods", Int64.Type}, {"is_complete", type logical}, {"is_break", type logical},
    {"is_calculated", type logical}, {"is_model", type logical}, {"is_reconstructed", type logical},
    {"source_name", type text}, {"note", type text}
})


// ---- Query: MinimumWage (fact) ---------------------------------------------------------------------------
fnReadProcessedCsv("minimum_wage_annual.csv", {
    {"city", type text}, {"year", Int64.Type}, {"status", type text}, {"gross_eur", type number},
    {"net_eur", type number}, {"net_status", type text}, {"periods", Int64.Type}, {"is_complete", type logical},
    {"is_calculated", type logical}, {"source_name", type text}, {"note", type text}
})


// ---- Query: Inflation (fact) -----------------------------------------------------------------------------
fnReadProcessedCsv("inflation_annual.csv", {
    {"city", type text}, {"year", Int64.Type}, {"status", type text}, {"hicp_avg_2025_100", type number},
    {"cumulative_since_2010", type number}, {"cumulative_status", type text}, {"periods", Int64.Type},
    {"is_complete", type logical}, {"source_name", type text}, {"note", type text}
})


// ---- Query: Coverage (dimension) -------------------------------------------------------------------------
fnReadProcessedCsv("coverage.csv", {
    {"city", type text}, {"measure", type text}, {"status", type text}, {"first", type text},
    {"last", type text}, {"note", type text}
})


// ---- Query: CityConfidence (dimension) -------------------------------------------------------------------
fnReadProcessedCsv("city_confidence.csv", {
    {"city", type text}, {"measure", type text}, {"status", type text}, {"confidence", type text},
    {"source_tier", type text}, {"cap", type text}, {"crosscheck", type text}, {"recency", type text},
    {"years_covered", type text}, {"rule", type text}
})


// ---- Query: DimCity (dimension) --------------------------------------------------------------------------
// Cities come from the data (Coverage has every city); the sort order follows the project's city list.
let
    CityOrder = {"Skopje", "Belgrade", "Sofia", "Zagreb", "Ljubljana", "Bucharest", "Athens", "Tirana",
                 "Sarajevo", "Podgorica", "Pristina"},
    Countries = [Skopje = "North Macedonia", Belgrade = "Serbia", Sofia = "Bulgaria", Zagreb = "Croatia",
                 Ljubljana = "Slovenia", Bucharest = "Romania", Athens = "Greece", Tirana = "Albania",
                 Sarajevo = "Bosnia and Herzegovina", Podgorica = "Montenegro", Pristina = "Kosovo"],
    DistinctCities = Table.Distinct(Table.SelectColumns(Coverage, {"city"})),
    AddedCountry = Table.AddColumn(DistinctCities, "country", each Record.FieldOrDefault(Countries, [city]), type text),
    AddedSortOrder = Table.AddColumn(AddedCountry, "city_sort", each List.PositionOf(CityOrder, [city]) + 1, Int64.Type),
    // A city outside the list (sort 0) would mean the data and the scope have drifted apart: fail loudly.
    CheckedScope = if List.Contains(AddedSortOrder[city_sort], 0)
        then error Error.Record("Scope", "A city in coverage.csv is not one of the 11 capitals")
        else AddedSortOrder
in
    CheckedScope


// ---- Query: DimDate (dimension) --------------------------------------------------------------------------
// Daily calendar from 2010-01-01 to the end of the current year. Facts join on period_start.
let
    StartDate = #date(2010, 1, 1),
    EndDate = Date.EndOfYear(Date.From(DateTime.LocalNow())),
    Dates = List.Dates(StartDate, Duration.Days(EndDate - StartDate) + 1, #duration(1, 0, 0, 0)),
    DateTable = Table.FromList(Dates, Splitter.SplitByNothing(), type table [Date = date]),
    AddedYear = Table.AddColumn(DateTable, "Year", each Date.Year([Date]), Int64.Type),
    AddedQuarter = Table.AddColumn(AddedYear, "Quarter",
        each Text.From(Date.Year([Date])) & "-Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    AddedQuarterStart = Table.AddColumn(AddedQuarter, "QuarterStart", each Date.StartOfQuarter([Date]), type date),
    AddedMonthStart = Table.AddColumn(AddedQuarterStart, "MonthStart", each Date.StartOfMonth([Date]), type date),
    AddedMonthName = Table.AddColumn(AddedMonthStart, "Month", each Date.ToText([Date], "MMM yyyy", "en-US"), type text),
    AddedHalfYear = Table.AddColumn(AddedMonthName, "HalfYear",
        each Text.From(Date.Year([Date])) & (if Date.Month([Date]) <= 6 then "-H1" else "-H2"), type text)
in
    AddedHalfYear


// ---- Query: Sources (dimension) --------------------------------------------------------------------------
// Distinct source names and URLs across the contract files. A name without a URL in the data keeps a null URL.
let
    FromColumns = (sourceTable as table, nameColumn as text, urlColumn as nullable text, usedFor as text) as table =>
        let
            Names = Table.SelectColumns(sourceTable, List.RemoveNulls({nameColumn, urlColumn})),
            Renamed = Table.RenameColumns(Names,
                List.RemoveNulls({{nameColumn, "source_name"}, if urlColumn = null then null else {urlColumn, "source_url"}})),
            WithUrl = if urlColumn = null then Table.AddColumn(Renamed, "source_url", each null, type text) else Renamed,
            NonEmpty = Table.SelectRows(WithUrl, each [source_name] <> null),
            Tagged = Table.AddColumn(NonEmpty, "used_for", each usedFor, type text)
        in
            Table.Distinct(Tagged),
    AllSources = Table.Combine({
        FromColumns(ApartmentPrices, "level_source", null, "apartment price level"),
        FromColumns(ApartmentPrices, "index_source", null, "apartment price index"),
        FromColumns(Gold, "source_name", "source_url", "gold price"),
        FromColumns(Fx, "source_name", "source_url", "exchange rates"),
        FromColumns(Salaries, "source_name", null, "average net wage"),
        FromColumns(MinimumWage, "source_name", null, "minimum wage"),
        FromColumns(Inflation, "source_name", null, "inflation")
    }),
    GroupedByName = Table.Group(AllSources, {"source_name"}, {
        {"source_url", each List.First(List.RemoveNulls([source_url])), type nullable text},
        {"used_for", each Text.Combine(List.Sort(List.Distinct([used_for])), ", "), type text}
    }),
    Sorted = Table.Sort(GroupedByName, {{"source_name", Order.Ascending}})
in
    Sorted
