"""FastAPI HTTP layer for the Reports app."""

from __future__ import annotations

from datetime import datetime

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import Response

from app.csv_export import MAX_EXPORT_ROWS, reports_to_csv, resolve_timezone
from app.models import ReportListResponse, ReportPublic, ReportStatus
from app.reports import query

app = FastAPI(title="SDD Workshop — Reports API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _fetch_reports(
    *,
    status: ReportStatus | None,
    date_from: datetime | None,
    date_to: datetime | None,
    sort: str,
    descending: bool,
) -> list[ReportPublic]:
    try:
        rows = query(
            status=status,
            date_from=date_from,
            date_to=date_to,
            sort=sort,
            descending=descending,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return [ReportPublic.from_internal(r) for r in rows]


@app.get("/reports", response_model=ReportListResponse)
def list_reports(
    status: ReportStatus | None = Query(None, description="Filter by status"),
    date_from: datetime | None = Query(None, description="Lower bound on created_at (inclusive)"),
    date_to: datetime | None = Query(None, description="Upper bound on created_at (inclusive)"),
    sort: str = Query("created_at", description="Sort field"),
    descending: bool = Query(True, description="Sort descending"),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
) -> ReportListResponse:
    """Return a paginated list of reports.

    Public fields only — `internal_id` and `owner_email` are stripped via
    `ReportPublic.from_internal`.
    """

    public = _fetch_reports(
        status=status,
        date_from=date_from,
        date_to=date_to,
        sort=sort,
        descending=descending,
    )
    page = public[offset : offset + limit]
    return ReportListResponse(
        items=page,
        total=len(public),
        offset=offset,
        limit=limit,
    )


@app.get("/reports.csv")
def export_reports_csv(
    status: ReportStatus | None = Query(None, description="Filter by status"),
    date_from: datetime | None = Query(None, description="Lower bound on created_at (inclusive)"),
    date_to: datetime | None = Query(None, description="Upper bound on created_at (inclusive)"),
    sort: str = Query("created_at", description="Sort field"),
    descending: bool = Query(True, description="Sort descending"),
    x_user_timezone: str | None = Header(None, alias="X-User-Timezone"),
) -> Response:
    """Export all matching reports as RFC 4180 CSV (no pagination)."""

    public = _fetch_reports(
        status=status,
        date_from=date_from,
        date_to=date_to,
        sort=sort,
        descending=descending,
    )
    if len(public) > MAX_EXPORT_ROWS:
        raise HTTPException(
            status_code=413,
            detail="Export exceeds maximum of 100000 rows",
        )

    tz = resolve_timezone(x_user_timezone)
    body = reports_to_csv(public, timezone=tz)
    return Response(
        content=body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="reports.csv"'},
    )
