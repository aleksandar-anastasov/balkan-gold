// Query name: DimDate. Paste into a blank query's Advanced Editor (powerbi/README.md).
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
