// Query name: fnReadProcessedCsv. Paste into a blank query's Advanced Editor (powerbi/README.md).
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
