// Query name: CityGroups. Paste into a blank query's Advanced Editor (powerbi/README.md).
// One row per dashboard group and capital in it, by membership today (scripts/build_groups.py). No relationships:
// the 'Group' slicer table and the Joins table are calculated from it (dax/model-tables.tmdl).
let
    Source = fnReadProcessedCsv("city_groups.csv", {
        {"group", type text}, {"group_sort", Int64.Type}, {"opposite_group", type text}, {"city", type text},
        {"country", type text}, {"membership", type text}, {"join_date", type date}, {"membership_group", type text}
    })
in
    Source
