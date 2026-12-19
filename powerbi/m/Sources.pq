// Query name: Sources. Paste into a blank query's Advanced Editor (powerbi/README.md).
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
