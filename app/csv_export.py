"""RFC 4180 CSV serialization for report exports."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from io import StringIO
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.models import ReportPublic

CSV_COLUMNS = ["id", "title", "status", "owner", "amount", "created_at"]
MAX_EXPORT_ROWS = 100_000


def resolve_timezone(header_value: str | None) -> ZoneInfo:
    """Parse X-User-Timezone; fall back to UTC when absent or invalid."""

    if not header_value or not header_value.strip():
        return ZoneInfo("UTC")
    try:
        return ZoneInfo(header_value.strip())
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def format_created_at(dt: datetime, tz: ZoneInfo) -> str:
    """Format a UTC stored timestamp in the target zone (no offset suffix)."""

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.astimezone(tz).strftime("%Y-%m-%dT%H:%M:%S")


def reports_to_csv(rows: list[ReportPublic], *, timezone: ZoneInfo) -> str:
    """Serialize public report rows to RFC 4180 CSV."""

    buf = StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for report in rows:
        writer.writerow(
            [
                report.id,
                report.title,
                report.status,
                report.owner,
                report.amount,
                format_created_at(report.created_at, timezone),
            ]
        )
    return buf.getvalue()
