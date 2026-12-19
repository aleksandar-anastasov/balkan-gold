// Query name: DimCity. Paste into a blank query's Advanced Editor (powerbi/README.md).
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
