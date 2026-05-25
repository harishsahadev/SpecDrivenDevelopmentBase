## Why

Users need to download the report dataset for offline analysis in spreadsheets and BI tools. The existing JSON endpoint is paginated and awkward for bulk export; a dedicated CSV download with the same filtering and sorting semantics fills that gap without changing the JSON API.

## What Changes

- Add `GET /reports.csv` returning the filtered, sorted report dataset as RFC 4180 CSV.
- Reuse the existing query layer (`app/reports.py`) for filter and sort parity with `GET /reports`.
- CSV exports all matching rows (no pagination); a hard cap of 100,000 rows returns HTTP 413 when exceeded.
- Public columns only: `id`, `title`, `status`, `owner`, `amount`, `created_at`. Internal fields (`internal_id`, `owner_email`) are never included.
- Format `created_at` in the timezone from the `X-User-Timezone` request header, falling back to UTC.
- Serialize CSV with the standard-library `csv` module (not handwritten escaping).
- Add pytest coverage in `tests/test_csv_export.py`.

## Capabilities

### New Capabilities

<!-- None — CSV export extends the existing reports capability rather than introducing a new one. -->

### Modified Capabilities

- `reports`: Add CSV export endpoint with filter/sort parity, RFC 4180 output, timezone-aware timestamps, internal-field exclusion, and row-cap error handling.

## Impact

- **API**: New endpoint `GET /reports.csv` alongside existing `GET /reports`.
- **Code**: `app/main.py` (route), new CSV serialization module (e.g. `app/csv_export.py`), possible shared query-parameter parsing.
- **Tests**: New `tests/test_csv_export.py`; existing `tests/test_reports.py` must remain green.
- **Dependencies**: No new packages — stdlib `csv` and `zoneinfo` only.
