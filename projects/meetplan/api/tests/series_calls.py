"""Intent: Give the tests of repeating meetings their common calls."""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from conftest import change_input, meeting_input


# :::tst:::hlp:::
def series_input(**changes: object) -> dict[str, Any]:
    """Give a repeat that works: Mondays 10:00 to 11:00 UTC in Banyan, four dates."""
    return meeting_input(days=[0], last_date="2027-01-18") | changes


def create_series(client: TestClient, **changes: object) -> dict[str, Any]:
    """Create a repeat that must work, and give its answer."""
    response = client.post("/api/series", json=series_input(**changes))
    assert response.status_code == 201, response.text
    return response.json()


def series_change(meeting: dict[str, Any], **changes: object) -> dict[str, Any]:
    """Give the input that changes nothing from a meeting on, apart from `changes`."""
    return change_input(meeting) | {"meeting_id": meeting["id"]} | changes


def change_series(client: TestClient, meeting: dict[str, Any], **changes: object) -> dict[str, Any]:
    """Change from a meeting on in a way that must work, and give the answer."""
    url = f"/api/series/{meeting['series_id']}"
    response = client.put(url, json=series_change(meeting, **changes))
    assert response.status_code == 200, response.text
    return response.json()


def stored(client: TestClient, meeting_id: int) -> dict[str, Any]:
    """Give a stored meeting."""
    return client.get(f"/api/meetings/{meeting_id}").json()


def local(meeting: dict[str, Any], zone_name: str) -> str:
    """Give the local start and end of a meeting, as "10:00-11:00"."""
    zone = ZoneInfo(zone_name)
    start = datetime.fromisoformat(meeting["starts_at"]).astimezone(zone)
    end = datetime.fromisoformat(meeting["ends_at"]).astimezone(zone)
    return f"{start:%H:%M}-{end:%H:%M}"
