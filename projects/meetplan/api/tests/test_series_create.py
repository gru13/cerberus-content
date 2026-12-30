"""Intent: Test a new repeating meeting."""

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from conftest import FakeClock, answers, create, table_rows
from meetplan.factory import create_app
from series_calls import create_series, local, series_input

# :::tst:::int:::


def test_new_weekly_meeting(client: TestClient) -> None:
    series = create_series(client, last_date="2027-01-11")
    meetings = series.pop("meetings")
    assert series == {
        "id": 1,
        "days": [0],
        "start_time": "15:30",
        "minutes": 60,
        "time_zone": "Asia/Kolkata",
        "last_date": "2027-01-11",
    }
    assert [meeting["starts_at"] for meeting in meetings] == [
        "2026-12-28T10:00:00Z",
        "2027-01-04T10:00:00Z",
        "2027-01-11T10:00:00Z",
    ]
    for meeting in meetings:
        assert meeting["series_id"] == 1
        assert meeting["changed_alone"] is False
        assert meeting["version"] == 1
        assert answers(meeting) == [(1, "accepted"), (2, "waiting"), (3, "waiting")]
        assert client.get(f"/api/meetings/{meeting['id']}").json() == meeting
    assert client.get("/api/series/1").json() == series


@pytest.mark.parametrize(
    ("first", "last", "utc"),
    [
        ("2027-03-22", "2027-04-05", ["09:00", "08:00", "08:00"]),
        ("2026-10-19", "2026-11-02", ["08:00", "09:00", "09:00"]),
    ],
)
def test_local_time_stays_when_the_clocks_change(
    client: TestClient, first: str, last: str, utc: list[str]
) -> None:
    offset = "+01:00" if utc[0] == "09:00" else "+02:00"
    meetings = create_series(
        client,
        organiser_id=5,
        starts_at=f"{first}T10:00:00{offset}",
        ends_at=f"{first}T11:00:00{offset}",
        last_date=last,
    )["meetings"]
    assert [meeting["starts_at"][11:16] for meeting in meetings] == utc
    assert [local(meeting, "Europe/Berlin") for meeting in meetings] == ["10:00-11:00"] * 3
    assert len({local(meeting, "Asia/Kolkata") for meeting in meetings}) == 2


@pytest.mark.parametrize(
    ("days", "dates"),
    [
        (list(range(7)), ["28", "29", "30", "31", "01", "02", "03", "04"]),
        ([3, 0], ["28", "31", "04"]),
    ],
)
def test_days_of_the_week(client: TestClient, days: list[int], dates: list[str]) -> None:
    series = create_series(client, days=days, last_date="2027-01-04")
    assert series["days"] == sorted(days)
    assert [meeting["starts_at"][8:10] for meeting in series["meetings"]] == dates


def test_one_year_is_allowed(client: TestClient) -> None:
    meetings = create_series(client, last_date="2027-12-28")["meetings"]
    assert len(meetings) == 53


def test_weekday_is_the_one_of_the_organiser(client: TestClient) -> None:
    # Monday 20:00 UTC is already Tuesday in Kolkata.
    series = create_series(
        client,
        starts_at="2026-12-28T20:00:00Z",
        ends_at="2026-12-28T21:00:00Z",
        days=[1],
        last_date="2027-01-05",
    )
    assert [meeting["starts_at"][:10] for meeting in series["meetings"]] == [
        "2026-12-28",
        "2027-01-04",
    ]


def test_meetings_past_midnight_touch_and_fill_days(client: TestClient) -> None:
    values: dict[str, Any] = {"days": list(range(7)), "last_date": "2027-04-05"}
    for start, end in (("06:00", "18:00"), ("18:00", "06:00")):
        create_series(
            client,
            starts_at=f"2027-03-22T{start}:00+05:30",
            ends_at=f"2027-03-{23 if end < start else 22}T{end}:00+05:30",
            **values,
        )


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"days": [1]}, "days"),
        ({"last_date": "2026-12-27"}, "last_date"),
        ({"last_date": "2027-12-29"}, "last_date"),
        ({"last_date": "2027-02-30"}, "last_date"),
        (
            {
                "starts_at": "9999-12-27T10:00:00Z",
                "ends_at": "9999-12-27T22:00:00Z",
                "days": list(range(7)),
                "organiser_id": 4,
                "last_date": "9999-12-31",
            },
            None,
        ),
        (
            {"starts_at": "9999-12-31T23:00:00Z", "ends_at": "9999-12-31T23:30:00Z"},
            "starts_at",
        ),
    ],
)
def test_dates_that_cannot_repeat(
    client: TestClient, database_path: Path, changes: dict[str, Any], field: str | None
) -> None:
    before = table_rows(database_path)
    response = client.post("/api/series", json=series_input(**changes))
    if field is None:
        assert response.status_code == 201
        return
    assert response.status_code == 422
    assert response.json()["code"] == "series.dates_invalid"
    assert list(response.json()["details"]) == [field]
    assert table_rows(database_path) == before


@pytest.mark.parametrize(
    ("changes", "status", "code"),
    [
        ({"days": []}, 422, "input.invalid"),
        ({"days": [7]}, 422, "input.invalid"),
        ({"days": [0, 0]}, 422, "input.invalid"),
        ({"ends_at": "2026-12-28T10:05:00Z"}, 422, "meeting.length_invalid"),
        ({"organiser_id": 9}, 422, "person.unknown"),
        ({"person_ids": [9]}, 422, "person.unknown"),
        ({"room_id": 9}, 422, "room.unknown"),
        ({"room_id": 3, "person_ids": [2, 3, 4, 5]}, 409, "room.too_small"),
    ],
)
def test_refused_series_saves_nothing(
    client: TestClient, database_path: Path, changes: dict[str, Any], status: int, code: str
) -> None:
    before = table_rows(database_path)
    response = client.post("/api/series", json=series_input(**changes))
    assert response.status_code == status
    assert response.json()["code"] == code
    assert table_rows(database_path) == before


def test_every_taken_date_is_named(client: TestClient, database_path: Path) -> None:
    for day in ("2027-01-11", "2027-01-04"):
        create(client, starts_at=f"{day}T10:30:00Z", ends_at=f"{day}T11:30:00Z")
    before = table_rows(database_path)
    response = client.post("/api/series", json=series_input(last_date="2027-03-01"))
    assert response.status_code == 409
    assert response.json()["code"] == "series.room_taken"
    assert response.json()["details"] == {
        "room_id": "Banyan is taken on 2 dates.",
        "dates": "2027-01-04, 2027-01-11",
    }
    assert table_rows(database_path) == before


def test_two_series_for_one_room_at_once(database_path: Path, clock: FakeClock) -> None:
    app = create_app(database_path, clock, with_example=False)
    barrier = threading.Barrier(2, timeout=10)

    def book_once(_: int) -> int:
        client = TestClient(app)
        barrier.wait()
        return client.post("/api/series", json=series_input()).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(book_once, range(2)))
    assert statuses == [201, 409]
    assert len(table_rows(database_path)["series"]) == 1


def test_unknown_series(client: TestClient) -> None:
    response = client.get("/api/series/1")
    assert response.status_code == 404
    assert response.json()["code"] == "series.not_found"


def test_example_planning_repeats_eight_weeks(example_client: TestClient) -> None:
    found = example_client.get("/api/search", params={"text": "monday planning"}).json()
    # Only the weeks after the clock are upcoming.
    starts = [datetime.fromisoformat(meeting["starts_at"]) for meeting in found["meetings"]]
    local_starts = [start.astimezone(ZoneInfo("Asia/Kolkata")) for start in starts]
    assert [f"{start:%a %H:%M}" for start in local_starts] == ["Mon 10:00"] * 7
    assert {tuple(answers(meeting)) for meeting in found["meetings"]} == {
        ((1, "accepted"), (2, "accepted"), (3, "accepted"))
    }
    assert example_client.get("/api/series/1").json()["last_date"] == "2027-02-15"
