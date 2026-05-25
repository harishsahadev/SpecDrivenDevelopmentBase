"""Tests for GET /reports/export per exercises/01_lightweight_spec/SPEC_TEMPLATE.md."""

from __future__ import annotations

import csv
import io
from datetime import datetime

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _parse_export(text: str) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(text))
    return list(reader)


def test_reports_page_includes_export_button() -> None:
    r = client.get("/reports/page")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "Export CSV" in r.text


def test_export_returns_csv_with_header_and_row_count() -> None:
    r = client.get("/reports/export")
    assert r.status_code == 200
    assert r.headers["content-type"] == "text/csv; charset=utf-8"
    rows = _parse_export(r.text)
    assert list(rows[0].keys()) == [
        "id",
        "title",
        "status",
        "owner",
        "amount",
        "created_at",
    ]
    assert len(rows) == 120


def test_export_respects_status_filter() -> None:
    export = client.get("/reports/export", params={"status": "approved"})
    list_resp = client.get("/reports", params={"status": "approved", "limit": 200})
    assert export.status_code == 200
    rows = _parse_export(export.text)
    assert len(rows) == list_resp.json()["total"]
    assert all(row["status"] == "approved" for row in rows)


def test_export_rejects_bad_sort_field() -> None:
    r = client.get("/reports/export", params={"sort": "owner_email"})
    assert r.status_code == 400
    assert r.json() == {"detail": "Unsupported sort field: 'owner_email'"}


def test_export_omits_internal_fields() -> None:
    r = client.get("/reports/export")
    assert r.status_code == 200
    assert "internal_id" not in r.text
    assert "owner_email" not in r.text


def test_export_escapes_special_characters_in_title() -> None:
    r = client.get("/reports/export")
    assert r.status_code == 200
    rows = _parse_export(r.text)
    special = next(
        row
        for row in rows
        if "commas" in row["title"] and "quotes" in row["title"]
    )
    assert special["title"] == 'CSV with commas, "quotes" and newlines\nin the title'
    assert "\n" in special["title"]


def test_export_formats_created_at_with_user_timezone_header() -> None:
    export_utc = client.get("/reports/export")
    assert export_utc.status_code == 200
    first_utc = _parse_export(export_utc.text)[0]

    export_ny = client.get(
        "/reports/export",
        headers={"X-User-Timezone": "America/New_York"},
    )
    assert export_ny.status_code == 200
    by_id = {row["id"]: row for row in _parse_export(export_ny.text)}
    first_ny = by_id[first_utc["id"]]

    utc_dt = datetime.fromisoformat(first_utc["created_at"])
    ny_dt = datetime.fromisoformat(first_ny["created_at"])
    assert utc_dt == ny_dt
    assert first_utc["created_at"].endswith("+00:00")
    assert first_ny["created_at"] != first_utc["created_at"]
    assert ny_dt.utcoffset() != utc_dt.utcoffset()
