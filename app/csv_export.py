"""RFC 4180 CSV serialization for report exports."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.models import Report, ReportPublic

CSV_HEADER = ["id", "title", "status", "owner", "amount", "created_at"]


def resolve_timezone(user_timezone: str | None) -> ZoneInfo:
    if not user_timezone:
        return ZoneInfo("UTC")
    try:
        return ZoneInfo(user_timezone)
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def format_created_at(dt: datetime, tz: ZoneInfo) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(tz).isoformat()


def reports_to_csv(rows: list[Report], user_timezone: str | None) -> str:
    tz = resolve_timezone(user_timezone)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(CSV_HEADER)
    for report in rows:
        pub = ReportPublic.from_internal(report)
        writer.writerow(
            [
                pub.id,
                pub.title,
                pub.status,
                pub.owner,
                pub.amount,
                format_created_at(pub.created_at, tz),
            ]
        )
    return buf.getvalue()
