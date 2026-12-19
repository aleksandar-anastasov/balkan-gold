// Query name: Coverage. Paste into a blank query's Advanced Editor (powerbi/README.md).
fnReadProcessedCsv("coverage.csv", {
    {"city", type text}, {"measure", type text}, {"status", type text}, {"first", type text},
    {"last", type text}, {"note", type text}
})
