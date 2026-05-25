## Context

The Reports API currently exposes `GET /reports` for paginated JSON. Filter and sort logic lives in `app/reports.query()`, shared between endpoints. Internal fields (`internal_id`, `owner_email`) are stripped via `ReportPublic`. The seed dataset includes edge-case titles with commas, quotes, and newlines to exercise RFC 4180 compliance.

Workshop constraints: stdlib `csv` module only, no new dependencies, no auth, no XLSX/PDF.

## Goals / Non-Goals

**Goals:**

- Add `GET /reports.csv` with filter/sort parity to `GET /reports`.
- Return all matching rows (no `offset`/`limit`) up to a 100,000-row cap.
- Emit RFC 4180 CSV with public columns only.
- Format `created_at` in the caller's timezone via `X-User-Timezone`, defaulting to UTC.
- Return HTTP 413 with a structured JSON error when the cap is exceeded.

**Non-Goals:**

- Pagination on the CSV endpoint.
- Excel (XLSX) or PDF export.
- Authentication or per-user row filtering.
- Streaming responses or background jobs.

## Decisions

### 1. Separate route `GET /reports.csv` (not `Accept` negotiation on `/reports`)

**Choice:** Dedicated path `/reports.csv`.

**Rationale:** Clear content-type semantics, simpler routing, and no risk of breaking existing JSON clients. FastAPI treats `.csv` as a distinct path segment.

**Alternative considered:** `GET /reports?format=csv` — rejected because it couples two response shapes on one route and complicates the existing paginated JSON contract.

### 2. CSV serialization in `app/csv_export.py`

**Choice:** Pure function `reports_to_csv(rows: list[ReportPublic], *, timezone: ZoneInfo) -> str` using `csv.writer` on `io.StringIO`.

**Rationale:** Keeps HTTP concerns in `main.py`, makes serialization unit-testable, and matches the existing split between `reports.py` (query) and `main.py` (HTTP).

**Alternative considered:** Inline in the route handler — rejected for testability.

### 3. Reuse `query()` without pagination

**Choice:** Call `query()` with the same parameters as JSON list, then check `len(rows) > 100_000` before serialization.

**Rationale:** Guaranteed filter/sort parity. The cap check is cheap on 120-row seed data and documents intent clearly.

### 4. Timezone via `X-User-Timezone` header

**Choice:** Read optional header; parse with `zoneinfo.ZoneInfo`. Invalid values fall back to UTC (or return 400 — see Open Questions).

**Rationale:** Matches project convention in `AGENTS.md`. Convert `created_at` (stored UTC) to the target zone and format as ISO 8601 without offset suffix for CSV readability (e.g. `2026-03-15T14:30:00`).

### 5. Response headers

**Choice:** `Content-Type: text/csv; charset=utf-8`, `Content-Disposition: attachment; filename="reports.csv"`.

**Rationale:** Standard for downloadable CSV; UTF-8 matches Python 3 defaults and RFC 4180.

### 6. Row-cap error body

**Choice:** HTTP 413 with JSON body `{"detail": "Export exceeds maximum of 100000 rows"}` (FastAPI default error shape).

**Rationale:** Consistent with existing 400 errors on bad sort fields; clients can distinguish cap errors from success.

## Risks / Trade-offs

- **[Memory]** Loading all matching rows into memory before serialization → Acceptable for workshop scale; cap at 100k prevents runaway exports.
- **[Timezone invalid values]** Unrecognized `X-User-Timezone` values → Mitigation: fall back to UTC (document in spec).
- **[Filter drift]** JSON and CSV endpoints diverge if query params are duplicated manually → Mitigation: share `query()` call and extract shared query-param definitions if needed.

## Migration Plan

No migration required. New endpoint is additive. Deploy and verify with `pytest -q`.

## Open Questions

- Should an invalid `X-User-Timezone` return HTTP 400 or silently fall back to UTC? **Proposed:** fall back to UTC to keep exports usable.
