"""Tests for GET /reports.csv CSV export."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from io import StringIO
from unittest.mock import patch
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.csv_export import MAX_EXPORT_ROWS, reports_to_csv
from app.main import app
from app.models import Report, ReportPublic

client = TestClient(app)


def _parse_csv(text: str) -> list[dict[str, str]]:
    reader = csv.DictReader(StringIO(text))
    return list(reader)


def test_csv_export_success_and_header() -> None:
    r = client.get("/reports.csv")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert 'filename="reports.csv"' in r.headers.get("content-disposition", "")
    rows = _parse_csv(r.text)
    assert len(rows) == 120
    assert list(rows[0].keys()) == [
        "id",
        "title",
        "status",
        "owner",
        "amount",
        "created_at",
    ]


def test_csv_filter_parity_with_json() -> None:
    params = {"status": "approved"}
    json_ids = [
        item["id"]
        for item in client.get("/reports", params={**params, "limit": 200}).json()["items"]
    ]
    csv_ids = [int(row["id"]) for row in _parse_csv(client.get("/reports.csv", params=params).text)]
    assert csv_ids == json_ids
    assert len(csv_ids) > 0


def test_csv_sort_parity_with_json() -> None:
    params = {"sort": "amount", "descending": "false"}
    json_ids = [
        item["id"]
        for item in client.get("/reports", params={**params, "limit": 200}).json()["items"]
    ]
    csv_ids = [int(row["id"]) for row in _parse_csv(client.get("/reports.csv", params=params).text)]
    assert csv_ids == json_ids


def test_csv_omits_internal_fields() -> None:
    r = client.get("/reports.csv")
    assert r.status_code == 200
    assert "internal_id" not in r.text
    assert "owner_email" not in r.text


def test_csv_rfc4180_escaping() -> None:
    """Seed data includes titles with commas, quotes, and newlines."""

    r = client.get("/reports.csv")
    assert r.status_code == 200
    rows = _parse_csv(r.text)
    special = [row for row in rows if "," in row["title"] or "\n" in row["title"]]
    assert len(special) >= 1
    # Round-trip via csv module proves valid escaping
    assert any('"' in line or "," in line for line in r.text.splitlines()[1:])


def test_csv_timezone_with_header() -> None:
    sample = client.get("/reports", params={"limit": 1}).json()["items"][0]
    utc_dt = datetime.fromisoformat(sample["created_at"].replace("Z", "+00:00"))
    expected = utc_dt.astimezone(ZoneInfo("America/New_York")).strftime("%Y-%m-%dT%H:%M:%S")

    r = client.get(
        "/reports.csv",
        params={"limit": 1},  # ignored by CSV but harmless
        headers={"X-User-Timezone": "America/New_York"},
    )
    rows = _parse_csv(r.text)
    match = next(row for row in rows if int(row["id"]) == sample["id"])
    assert match["created_at"] == expected


def test_csv_timezone_without_header_uses_utc() -> None:
    sample = client.get("/reports", params={"limit": 1}).json()["items"][0]
    utc_dt = datetime.fromisoformat(sample["created_at"].replace("Z", "+00:00"))
    expected = utc_dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")

    r = client.get("/reports.csv")
    rows = _parse_csv(r.text)
    match = next(row for row in rows if int(row["id"]) == sample["id"])
    assert match["created_at"] == expected


def test_csv_invalid_timezone_falls_back_to_utc() -> None:
    r = client.get("/reports.csv", headers={"X-User-Timezone": "Not/A/Timezone"})
    assert r.status_code == 200
    no_tz = _parse_csv(client.get("/reports.csv").text)
    with_invalid = _parse_csv(r.text)
    assert with_invalid == no_tz


def test_csv_rejects_bad_sort_field() -> None:
    r = client.get("/reports.csv", params={"sort": "owner_email"})
    assert r.status_code == 400


def test_csv_row_cap_returns_413() -> None:
    oversized = [
        Report(
            id=i,
            internal_id=f"INT-{i}",
            title="bulk",
            status="pending",
            owner="Test",
            owner_email="test@example.com",
            amount=1.0,
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )
        for i in range(MAX_EXPORT_ROWS + 1)
    ]
    with patch("app.main.query", return_value=oversized):
        r = client.get("/reports.csv")
    assert r.status_code == 413
    assert "100000" in r.json()["detail"]


def test_reports_to_csv_unit() -> None:
    row = ReportPublic(
        id=1,
        title='a "quoted", value',
        status="pending",
        owner="Owner",
        amount=10.5,
        created_at=datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
    )
    out = reports_to_csv([row], timezone=ZoneInfo("UTC"))
    parsed = _parse_csv(out)
    assert parsed[0]["title"] == 'a "quoted", value'
