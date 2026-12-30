"""Intent: Test the week of a person and the meetings of a time range."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from conftest import create


def week(client: TestClient, monday: str, zone: str, person: int = 1) -> dict[str, Any]:
    """Give the answer for one week."""
    return client.get(f"/api/weeks/{monday}", params={"person": person, "tz": zone}).json()


def titles(answer: dict[str, Any]) -> list[str]:
    """Give the titles of the meetings of an answer."""
    return [meeting["title"] for meeting in answer["meetings"]]


def book(client: TestClient, title: str, starts_at: str, ends_at: str) -> None:
    """Create an online meeting of person 1 with a title and a time."""
    create(client, title=title, room_id=None, starts_at=starts_at, ends_at=ends_at)


# :::tst:::int:::
# Each case has the start and the end of the week in UTC.
@pytest.mark.parametrize(
    ("monday", "zone", "first", "last"),
    [
        ("2026-12-28", "Asia/Kolkata", "2026-12-27T18:30", "2027-01-03T18:30"),
        ("2027-03-22", "Europe/Berlin", "2027-03-21T23:00", "2027-03-28T22:00"),
        ("2026-10-19", "Europe/Berlin", "2026-10-18T22:00", "2026-10-25T23:00"),
        ("2027-03-22", "Europe/London", "2027-03-22T00:00", "2027-03-28T23:00"),
        ("2026-10-19", "Europe/London", "2026-10-18T23:00", "2026-10-26T00:00"),
    ],
)
def test_week_from_local_monday_to_local_monday(
    client: TestClient, monday: str, zone: str, first: str, last: str
) -> None:
    start = datetime.fromisoformat(f"{first}Z")
    end = datetime.fromisoformat(f"{last}Z")
    quarter = timedelta(minutes=15)
    for title, moment in (
        ("before", start - quarter),
        ("first", start),
        ("last", end - quarter),
        ("after", end),
    ):
        book(client, title, moment.isoformat(), (moment + quarter).isoformat())
    assert titles(week(client, monday, zone)) == ["first", "last"]


def test_meeting_past_sunday_midnight_is_in_both_weeks(client: TestClient) -> None:
    book(client, "Night", "2027-01-03T18:00:00Z", "2027-01-03T19:00:00Z")
    assert titles(week(client, "2026-12-28", "Asia/Kolkata")) == ["Night"]
    assert titles(week(client, "2027-01-04", "Asia/Kolkata")) == ["Night"]


def test_week_answer(client: TestClient) -> None:
    meeting = create(client)
    assert week(client, "2026-12-28", "Asia/Kolkata") == {
        "monday": "2026-12-28",
        "time_zone": "Asia/Kolkata",
        "meetings": [meeting],
    }


def test_week_has_only_meetings_of_the_person_also_declined(example_client: TestClient) -> None:
    found = titles(week(example_client, "2026-12-28", "Asia/Kolkata", person=5))
    assert found == [
        "Release check",
        "API walk-through",
        "Sprint demo",
        "Plan the first quarter",
    ]
    asha = titles(week(example_client, "2026-12-28", "Asia/Kolkata"))
    assert "Office move" in asha


def test_week_is_sorted_by_start_then_id(client: TestClient) -> None:
    book(client, "late", "2026-12-29T10:00:00Z", "2026-12-29T11:00:00Z")
    book(client, "early", "2026-12-28T10:00:00Z", "2026-12-28T11:00:00Z")
    book(client, "early too", "2026-12-28T10:00:00Z", "2026-12-28T10:30:00Z")
    assert titles(week(client, "2026-12-28", "UTC")) == ["early", "early too", "late"]


def test_old_zone_name(client: TestClient) -> None:
    create(client)
    answer = week(client, "2026-12-28", "Asia/Calcutta")
    assert titles(answer) == ["Planning"]
    assert answer["time_zone"] == "Asia/Calcutta"


@pytest.mark.parametrize(
    ("monday", "zone", "person", "code"),
    [
        ("2026-12-29", "UTC", 1, "week.date_invalid"),
        ("2026-02-30", "UTC", 1, "week.date_invalid"),
        ("20261228", "UTC", 1, "week.date_invalid"),
        ("9999-12-27", "UTC", 1, "week.date_invalid"),
        ("0001-01-01", "Asia/Kolkata", 1, "week.date_invalid"),
        ("2026-12-28", "Mars/Base", 1, "time_zone.unknown"),
        ("2026-12-28", "../etc/passwd", 1, "time_zone.unknown"),
        ("2026-12-28", "x" * 300, 1, "time_zone.unknown"),
        ("2026-12-28", "UTC", 9, "person.unknown"),
        ("2026-12-28", "UTC", 0, "input.invalid"),
    ],
)
def test_refused_week(client: TestClient, monday: str, zone: str, person: int, code: str) -> None:
    response = client.get(f"/api/weeks/{monday}", params={"person": person, "tz": zone})
    assert response.status_code == 422
    assert response.json()["code"] == code
    expected = {"person.unknown": ["person"], "input.invalid": ["person"]}
    assert list(response.json()["details"]) == expected.get(code, [])


def test_range_gives_the_overlapping_meetings_of_everyone(client: TestClient) -> None:
    for title, start, end in (
        ("before", "09:00", "10:00"),
        ("into", "09:30", "10:30"),
        ("inside", "10:15", "10:45"),
        ("around", "09:00", "12:00"),
        ("out of", "10:45", "11:30"),
        ("after", "11:00", "12:00"),
    ):
        book(client, title, f"2026-12-28T{start}:00Z", f"2026-12-28T{end}:00Z")
    params = {"starts_at": "2026-12-28T15:30:00+05:30", "ends_at": "2026-12-28T11:00:00Z"}
    answer = client.get("/api/meetings", params=params).json()
    assert titles(answer) == ["around", "into", "inside", "out of"]


def test_range_of_exactly_seven_days(client: TestClient) -> None:
    params = {"starts_at": "2026-12-28T00:00:00Z", "ends_at": "2027-01-04T00:00:00Z"}
    assert client.get("/api/meetings", params=params).json() == {"meetings": []}


@pytest.mark.parametrize(
    ("starts_at", "ends_at", "code"),
    [
        ("2026-12-28T00:00:00Z", "2027-01-04T00:01:00Z", "range.invalid"),
        ("2026-12-28T00:00:00Z", "2026-12-28T00:00:00Z", "range.invalid"),
        ("2026-12-28T00:00:00", "2026-12-28T01:00:00Z", "input.invalid"),
        ("2026-12-28T00:00:01Z", "2026-12-28T01:00:00Z", "input.invalid"),
        ("0001-01-01T00:00:00+05:00", "2026-12-28T01:00:00Z", "input.invalid"),
    ],
)
def test_refused_range(client: TestClient, starts_at: str, ends_at: str, code: str) -> None:
    params = {"starts_at": starts_at, "ends_at": ends_at}
    response = client.get("/api/meetings", params=params)
    assert response.status_code == 422
    assert response.json()["code"] == code
