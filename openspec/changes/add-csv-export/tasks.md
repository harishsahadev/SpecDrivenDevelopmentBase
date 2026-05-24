## 1. CSV serialization module

- [x] 1.1 Create `app/csv_export.py` with `reports_to_csv()` using stdlib `csv` on `StringIO`
- [x] 1.2 Emit header row `id,title,status,owner,amount,created_at` and map `ReportPublic` fields only
- [x] 1.3 Format `created_at` in the requested timezone (UTC fallback for missing/invalid `X-User-Timezone`)

## 2. HTTP endpoint

- [x] 2.1 Add `GET /reports.csv` in `app/main.py` reusing `query()` with same filter/sort params as `GET /reports`
- [x] 2.2 Return HTTP 400 on invalid sort field (same as JSON endpoint)
- [x] 2.3 Return HTTP 413 with structured error when matching rows exceed 100,000
- [x] 2.4 Set `Content-Type: text/csv; charset=utf-8` and `Content-Disposition: attachment; filename="reports.csv"`

## 3. Tests

- [x] 3.1 Add `tests/test_csv_export.py` covering successful export and header row
- [x] 3.2 Test filter and sort parity with `GET /reports`
- [x] 3.3 Test internal fields never appear in CSV body
- [x] 3.4 Test RFC 4180 escaping for titles with commas, quotes, or newlines
- [x] 3.5 Test timezone formatting with and without `X-User-Timezone`
- [x] 3.6 Test HTTP 400 for bad sort field and HTTP 413 for row cap (mock or inject large result set)

## 4. Verification

- [x] 4.1 Run `pytest -q` and ensure all tests pass
- [x] 4.2 Run `openspec validate add-csv-export`
