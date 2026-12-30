"""Intent: Compare the search with a slow and obvious check of every quarter hour."""

from datetime import datetime, timedelta
from itertools import pairwise
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

QUARTER = timedelta(minutes=15)
NOW = datetime.fromisoformat("2026-12-30T04:30:00Z")


def at_work(person: dict[str, Any], start: datetime, end: datetime) -> bool:
    """Tell if a time is inside the work hours, read from the local clock of the person."""
    zone = ZoneInfo(person["time_zone"])
    first, last = start.astimezone(zone), end.astimezone(zone)
    return (
        first.weekday() < 5
        and first.date() == last.date()
        and person["work_start"] <= f"{first:%H:%M}"
        and f"{last:%H:%M}" <= person["work_end"]
    )


def overlaps(item: dict[str, Any], start: datetime, end: datetime) -> bool:
    """Tell if a stored meeting or a suggestion shares a moment with a time."""
    return (
        datetime.fromisoformat(item["starts_at"]) < end
        and datetime.fromisoformat(item["ends_at"]) > start
    )


def best_room(
    start: datetime,
    end: datetime,
    people: list[dict[str, Any]],
    rooms: list[dict[str, Any]],
    meetings: list[dict[str, Any]],
) -> int | None:
    """Give the room that a suggestion at this time must have, or None for no suggestion."""
    if start < NOW or not all(at_work(person, start, end) for person in people):
        return None
    now_on = [meeting for meeting in meetings if overlaps(meeting, start, end)]
    ids = {person["id"] for person in people}
    for meeting in now_on:
        for item in meeting["invitations"]:
            if item["person_id"] in ids and item["answer"] != "declined":
                return None
    taken = {meeting["room_id"] for meeting in now_on}
    fitting = [
        (room["seats"], room["id"])
        for room in rooms
        if room["seats"] >= len(people) and room["id"] not in taken
    ]
    return min(fitting)[1] if fitting else None


# :::tst:::int:::
@pytest.mark.parametrize(
    ("person_ids", "minutes", "zone"),
    [
        ([1], 15, "Asia/Kolkata"),
        ([1, 2, 3], 45, "Asia/Kolkata"),
        ([1, 4, 5], 30, "Europe/London"),
        ([2, 3], 120, "Pacific/Auckland"),
        ([1, 2, 3, 4, 5], 60, "UTC"),
    ],
)
def test_search_agrees_with_the_slow_check(
    example_client: TestClient, person_ids: list[int], minutes: int, zone: str
) -> None:
    data = {
        "person_ids": person_ids,
        "minutes": minutes,
        "from_date": "2026-12-29",
        "to_date": "2027-01-04",
        "time_zone": zone,
    }
    found = example_client.post("/api/free-times", json=data).json()["suggestions"]
    team = example_client.get("/api/people").json()["people"]
    people = [person for person in team if person["id"] in person_ids]
    rooms = example_client.get("/api/rooms").json()["rooms"]
    meetings = example_client.get("/api/search", params={"when": "upcoming"}).json()["meetings"]
    first = datetime(2026, 12, 29, tzinfo=ZoneInfo(zone)).astimezone(ZoneInfo("UTC"))
    last = datetime(2027, 1, 5, tzinfo=ZoneInfo(zone)).astimezone(ZoneInfo("UTC"))
    length = timedelta(minutes=minutes)

    rooms_found = {datetime.fromisoformat(item["starts_at"]): item["room_id"] for item in found}
    start = first
    while start + length <= last:
        room_id = best_room(start, start + length, people, rooms, meetings)
        if start in rooms_found:
            assert room_id == rooms_found.pop(start), start
        elif room_id is not None:
            # A quarter that fits is left out only when an earlier suggestion covers it.
            assert any(overlaps(item, start, start + QUARTER) for item in found), start
        start += QUARTER
    assert rooms_found == {}
    assert found
    assert all(a["ends_at"] <= b["starts_at"] for a, b in pairwise(found))
