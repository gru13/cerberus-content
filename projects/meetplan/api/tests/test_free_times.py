"""Intent: Test the search for a free time over HTTP."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from conftest import FakeClock, answer, create, table_rows

ASHA, MEERA, RAVI, TOM, LENA = 1, 2, 3, 4, 5


def search_input(**changes: object) -> dict[str, Any]:
    """Give a search that works: Asha, one hour, Monday 2027-01-04 in Kolkata."""
    data = {
        "person_ids": [ASHA],
        "minutes": 60,
        "from_date": "2027-01-04",
        "to_date": "2027-01-04",
        "time_zone": "Asia/Kolkata",
    }
    return data | changes


def search(client: TestClient, **changes: object) -> dict[str, Any]:
    """Search in a way that must work, and give the answer."""
    response = client.post("/api/free-times", json=search_input(**changes))
    assert response.status_code == 200, response.text
    return response.json()


def short(items: list[dict[str, Any]]) -> list[str]:
    """Give each time as "day hour:minute-hour:minute" in UTC."""
    return [f"{i['starts_at'][8:10]} {i['starts_at'][11:16]}-{i['ends_at'][11:16]}" for i in items]


def book(client: TestClient, starts_at: str, ends_at: str, **changes: object) -> dict[str, Any]:
    """Create an online meeting of Asha with a time."""
    values = {"room_id": None, "person_ids": [], "starts_at": starts_at, "ends_at": ends_at}
    return create(client, **(values | changes))


# :::tst:::int:::
def test_one_person_whole_day(client: TestClient) -> None:
    found = search(client)
    hours = ["03:30", "04:30", "05:30", "06:30", "07:30", "08:30", "09:30", "10:30", "11:30"]
    assert [item["starts_at"][11:16] for item in found["suggestions"]] == hours
    assert found["suggestions"][0] == {
        "starts_at": "2027-01-04T03:30:00Z",
        "ends_at": "2027-01-04T04:30:00Z",
        "room_id": 3,
    }
    assert found["people"] == [
        {
            "person_id": ASHA,
            "working": [{"starts_at": "2027-01-04T03:30:00Z", "ends_at": "2027-01-04T12:30:00Z"}],
            "busy": [],
        }
    ]


def test_two_people_in_kolkata(client: TestClient) -> None:
    found = search(client, person_ids=[MEERA, ASHA], minutes=480)
    assert [person["person_id"] for person in found["people"]] == [MEERA, ASHA]
    assert short(found["suggestions"]) == ["04 04:30-12:30"]


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        ("2027-01-04", ["04 09:00-10:00", "04 10:00-11:00", "04 11:00-12:00"]),
        ("2027-07-05", ["05 08:00-09:00", "05 09:00-10:00", "05 10:00-11:00", "05 11:00-12:00"]),
    ],
)
def test_three_zones_have_a_short_common_time(
    client: TestClient, day: str, expected: list[str]
) -> None:
    found = search(client, person_ids=[ASHA, TOM, LENA], from_date=day, to_date=day)
    assert short(found["suggestions"]) == expected


@pytest.mark.parametrize(
    ("person", "friday", "monday"),
    [
        (TOM, "26 09:00-17:00", "29 08:00-16:00"),
        (LENA, "26 08:00-16:00", "29 07:00-15:00"),
    ],
)
def test_work_times_around_the_clock_change(
    client: TestClient, person: int, friday: str, monday: str
) -> None:
    found = search(
        client,
        person_ids=[person],
        from_date="2027-03-26",
        to_date="2027-03-29",
        time_zone="Europe/Berlin",
    )
    assert short(found["people"][0]["working"]) == [friday, monday]


def test_person_day_differs_from_the_viewer_day(client: TestClient) -> None:
    found = search(
        client,
        person_ids=[TOM],
        from_date="2027-01-05",
        to_date="2027-01-05",
        time_zone="Pacific/Auckland",
    )
    assert short(found["people"][0]["working"]) == ["04 11:00-17:00", "05 09:00-11:00"]


def test_viewer_in_kolkata_and_person_in_london(client: TestClient) -> None:
    found = search(client, person_ids=[TOM], from_date="2027-01-09", to_date="2027-01-09")
    assert found["people"][0]["working"] == []
    assert found["suggestions"] == []


def test_touching_meetings_leave_the_gap_free(client: TestClient) -> None:
    book(client, "2027-01-04T03:30:00Z", "2027-01-04T06:00:00Z")
    book(client, "2027-01-04T07:00:00Z", "2027-01-04T12:30:00Z")
    assert short(search(client)["suggestions"]) == ["04 06:00-07:00"]


def test_declined_is_free_and_waiting_is_busy(client: TestClient) -> None:
    meeting = book(client, "2027-01-04T03:30:00Z", "2027-01-04T12:30:00Z", person_ids=[2, 3])
    answer(client, meeting, MEERA, "declined")
    meera, ravi = search(client, person_ids=[MEERA, RAVI])["people"]
    assert meera["busy"] == []
    assert ravi["busy"] == [
        {
            "starts_at": "2027-01-04T03:30:00Z",
            "ends_at": "2027-01-04T12:30:00Z",
            "title": "Planning",
        }
    ]


def test_meeting_past_midnight_is_cut_to_the_searched_time(client: TestClient) -> None:
    book(client, "2027-01-03T17:00:00Z", "2027-01-03T20:00:00Z", title="Night")
    busy = search(client)["people"][0]["busy"]
    assert busy == [
        {"starts_at": "2027-01-03T18:30:00Z", "ends_at": "2027-01-03T20:00:00Z", "title": "Night"}
    ]


def test_taken_rooms(client: TestClient) -> None:
    for room_id in (3, 1):
        book(
            client, "2027-01-04T03:30:00Z", "2027-01-04T04:30:00Z", room_id=room_id, organiser_id=4
        )
    assert search(client)["suggestions"][0]["room_id"] == 2
    book(client, "2027-01-04T03:30:00Z", "2027-01-04T04:30:00Z", room_id=2, organiser_id=5)
    assert search(client)["suggestions"][0]["starts_at"] == "2027-01-04T04:30:00Z"


@pytest.mark.parametrize(
    ("now", "first"),
    [("2027-01-04T06:00:00Z", "06:00"), ("2027-01-04T06:07:00Z", "06:15")],
)
def test_nothing_before_now(client: TestClient, clock: FakeClock, now: str, first: str) -> None:
    clock.time = FakeClock(now).time
    assert search(client)["suggestions"][0]["starts_at"][11:16] == first


@pytest.mark.parametrize(
    ("from_date", "to_date"),
    [("2026-12-21", "2026-12-25"), ("2027-01-02", "2027-01-03"), ("0001-01-01", "0001-01-02")],
)
def test_past_days_and_weekends_have_no_suggestion(
    client: TestClient, from_date: str, to_date: str
) -> None:
    found = search(
        client, person_ids=[ASHA, TOM], from_date=from_date, to_date=to_date, time_zone="UTC"
    )
    assert found["suggestions"] == []


def test_seven_days_are_allowed(client: TestClient) -> None:
    found = search(client, to_date="2027-01-10")
    days = {item["starts_at"][8:10] for item in found["suggestions"]}
    assert days == {"04", "05", "06", "07", "08"}


@pytest.mark.parametrize(
    ("changes", "code", "fields"),
    [
        ({"minutes": 0}, "input.invalid", ["minutes"]),
        ({"minutes": 20}, "input.invalid", ["minutes"]),
        ({"minutes": 735}, "input.invalid", ["minutes"]),
        ({"person_ids": []}, "input.invalid", ["person_ids"]),
        ({"person_ids": [1, 1]}, "input.invalid", ["person_ids"]),
        ({"person_ids": list(range(1, 102))}, "input.invalid", ["person_ids"]),
        ({"person_ids": [1, 9]}, "person.unknown", ["person_ids"]),
        ({"from_date": "2027-02-30"}, "dates.invalid", ["from_date"]),
        ({"to_date": "20270104"}, "dates.invalid", ["to_date"]),
        ({"to_date": "2027-01-03"}, "dates.invalid", ["to_date"]),
        ({"to_date": "2027-01-11"}, "dates.invalid", ["to_date"]),
        ({"from_date": "0001-01-01", "to_date": "0001-01-01"}, "dates.invalid", ["from_date"]),
        ({"from_date": "9999-12-31", "to_date": "9999-12-31"}, "dates.invalid", ["from_date"]),
        ({"time_zone": "Mars/Base"}, "time_zone.unknown", []),
    ],
)
def test_refused_search(
    client: TestClient, changes: dict[str, Any], code: str, fields: list[str]
) -> None:
    response = client.post("/api/free-times", json=search_input(**changes))
    assert response.status_code == 422
    assert response.json()["code"] == code
    assert list(response.json()["details"]) == fields


def test_search_stores_nothing(example_client: TestClient, database_path: Path) -> None:
    before = table_rows(database_path)
    search(example_client, person_ids=[1, 2, 3, 4, 5])
    assert table_rows(database_path) == before
