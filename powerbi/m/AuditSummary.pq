// Query name: AuditSummary. Paste into a blank query's Advanced Editor (powerbi/README.md).
// One row: the latest Official data audit (qa/audit/audit_official.py, weekly in GitHub Actions), read by the
// "Data audit" lines on How we calculate and the Sources and licences footer. No relationships.
let
    Source = fnReadProcessedCsv("audit_summary.csv", {
        {"audit_date", type date}, {"checks", Int64.Type}, {"matches", Int64.Type}, {"not_checked", Int64.Type},
        {"mismatches", Int64.Type}, {"explained", Int64.Type}
    })
in
    Source
