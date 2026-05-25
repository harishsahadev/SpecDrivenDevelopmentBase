# Capability: reports

## Purpose

The Reports capability lets a user fetch, filter, sort, and paginate the report dataset.
Internal-only fields (`internal_id`, `owner_email`) MUST NEVER appear in any user-facing
response.
## Requirements
### Requirement: List reports as JSON
THE system SHALL expose `GET /reports` returning a paginated JSON list of reports.

#### Scenario: default pagination
- **WHEN** the user calls `GET /reports` with no query parameters
- **THEN** the response SHALL contain at most 20 items
- **AND** the response SHALL include `total`, `offset`, and `limit`

#### Scenario: filter by status
- **WHEN** the user passes `?status=approved`
- **THEN** every returned item SHALL have `status` equal to `approved`

#### Scenario: filter by date range
- **WHEN** the user passes `?date_from=` and/or `?date_to=`
- **THEN** every returned item SHALL have `created_at` within the (inclusive) range

#### Scenario: sort
- **WHEN** the user passes `?sort=<field>&descending=<bool>`
- **THEN** items SHALL be sorted by that field in the requested direction
- **AND** if `<field>` is not a permitted sort field, the response SHALL be HTTP 400

### Requirement: Internal fields are never exposed
THE system SHALL never include `internal_id` or `owner_email` in any user-facing response.

#### Scenario: omitted from JSON
- **WHEN** the user receives any `/reports` response
- **THEN** the JSON SHALL NOT contain `internal_id` or `owner_email`

### Requirement: Health endpoint
THE system SHALL expose `GET /health` returning `{"status": "ok"}` with HTTP 200.

#### Scenario: liveness probe
- **WHEN** the user calls `GET /health`
- **THEN** the response status SHALL be 200
- **AND** the response body SHALL equal `{"status": "ok"}`

### Requirement: Export reports as CSV
THE system SHALL expose `GET /reports.csv` returning the filtered and sorted report dataset as RFC 4180 CSV.

#### Scenario: successful export
- **WHEN** the user calls `GET /reports.csv` with valid query parameters
- **THEN** the response status SHALL be 200
- **AND** the `Content-Type` SHALL be `text/csv`
- **AND** the body SHALL be valid RFC 4180 CSV with a header row

#### Scenario: filter parity
- **WHEN** the user passes the same `status`, `date_from`, and/or `date_to` query parameters as to `GET /reports`
- **THEN** the CSV SHALL contain exactly those rows (same filter semantics, no pagination)

#### Scenario: sort parity
- **WHEN** the user passes `sort` and `descending` query parameters
- **THEN** rows in the CSV SHALL appear in the same order as an unpaginated `GET /reports` call with identical parameters

#### Scenario: invalid sort field
- **WHEN** the user passes a `sort` value that is not a permitted sort field
- **THEN** the response status SHALL be HTTP 400

#### Scenario: RFC 4180 special characters
- **WHEN** a report field contains commas, double quotes, or newlines
- **THEN** the CSV SHALL escape those values per RFC 4180 (using the standard-library `csv` module)

### Requirement: CSV column set
THE CSV export SHALL include exactly these columns, in order: `id`, `title`, `status`, `owner`, `amount`, `created_at`.

#### Scenario: header row
- **WHEN** the user receives a CSV export
- **THEN** the first row SHALL be the column header: `id,title,status,owner,amount,created_at`

#### Scenario: public fields only
- **WHEN** the user receives a CSV export
- **THEN** the CSV SHALL NOT contain `internal_id` or `owner_email`

### Requirement: CSV export row cap
THE system SHALL reject CSV exports when the matching dataset exceeds 100,000 rows.

#### Scenario: row cap exceeded
- **WHEN** the matching dataset exceeds 100,000 rows
- **THEN** the response status SHALL be HTTP 413
- **AND** the response body SHALL be a structured error describing the cap

### Requirement: Timezone-aware timestamps in CSV
THE system SHALL format `created_at` values in the CSV according to the timezone in the `X-User-Timezone` request header, falling back to UTC when the header is absent or invalid.

#### Scenario: timezone header present
- **WHEN** the user calls `GET /reports.csv` with a valid `X-User-Timezone` header (e.g. `America/New_York`)
- **THEN** every `created_at` value in the CSV SHALL reflect that timezone

#### Scenario: timezone header absent
- **WHEN** the user calls `GET /reports.csv` without an `X-User-Timezone` header
- **THEN** every `created_at` value in the CSV SHALL be formatted in UTC

#### Scenario: invalid timezone header
- **WHEN** the user calls `GET /reports.csv` with an unrecognized `X-User-Timezone` value
- **THEN** every `created_at` value in the CSV SHALL be formatted in UTC

