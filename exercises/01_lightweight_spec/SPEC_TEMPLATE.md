# Spec — Reports CSV export (v0.1)

> Fill in every section. Keep it under one page. Be concrete.

## What

`GET /reports/export` returns all reports matching the same filters as `GET /reports`, as an RFC 4180 CSV download with public columns only and `created_at` shown in the caller's timezone. The reports UI (`app/static/reports.html`) gets an **Export CSV** button that triggers that download using the page's current filters.

## Acceptance criteria

Use EARS (`WHEN <condition> THE SYSTEM SHALL <behavior>`) or Given/When/Then. Each line
must be falsifiable by a test.

- WHEN a client calls `GET /reports/export` with no filters THE SYSTEM SHALL return `200`, `Content-Type: text/csv; charset=utf-8`, a header row `id,title,status,owner,amount,created_at`, and one data row per report in the seed dataset (120 rows).
- WHEN query params `status`, `date_from`, `date_to`, `sort`, and `descending` are used THE SYSTEM SHALL apply the same filtering and sorting as `GET /reports` (reuse `app.reports.query`; no `offset`/`limit`).
- WHEN `sort` is not one of `id`, `title`, `status`, `owner`, `amount`, `created_at` THE SYSTEM SHALL return `400` with a JSON body `{"detail": "Unsupported sort field: '...'"}` (same as `/reports`).
- WHEN the CSV body is inspected THE SYSTEM SHALL never contain the substrings `internal_id` or `owner_email`.
- WHEN a cell value contains commas, double quotes, or newlines THE SYSTEM SHALL escape it per RFC 4180 using the standard library `csv` module (not hand-rolled quoting).
- WHEN the request includes header `X-User-Timezone: America/New_York` THE SYSTEM SHALL format every `created_at` value in that zone (ISO-8601 with offset); WHEN the header is absent THE SYSTEM SHALL use UTC.
- WHEN the user opens the reports page (`GET /reports/page` serves `app/static/reports.html`) and clicks **Export CSV** THE SYSTEM SHALL request `GET /reports/export` with the same `status`, `date_from`, `date_to`, `sort`, and `descending` values shown on the page, set header `X-User-Timezone` to the browser's IANA zone (`Intl.DateTimeFormat().resolvedOptions().timeZone`), and save the response as a `.csv` file.

## Out of scope

(List things this feature explicitly does NOT do. Be generous — what you exclude is as
important as what you include.)

- Pagination (`offset`/`limit`) on export — export is all matching rows
- Excel, PDF, gzip, or async/scheduled delivery
- Authentication changes; any new columns beyond `ReportPublic`

## Tests required

(Name the test file and list the test cases. The agent should add these.)

- `tests/test_csv_export.py`
  - `test_export_returns_csv_with_header_and_row_count`
  - `test_export_respects_status_filter`
  - `test_export_rejects_bad_sort_field`
  - `test_export_omits_internal_fields`
  - `test_export_escapes_special_characters_in_title`
  - `test_export_formats_created_at_with_user_timezone_header`

## Notes

Serialize via `csv.writer` into a `StringIO`, then return the string as the response body. Wire the export button with `fetch` (not a plain `<a>`) so `X-User-Timezone` is sent. Keep existing `tests/test_reports.py` green.
