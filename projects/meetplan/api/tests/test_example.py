"""Intent: Test the example data of a new database."""

from datetime import datetime
from itertools import combinations
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from conftest import FakeClock, table_rows
from meetplan.factory import create_app

KOLKATA = ZoneInfo("Asia/Kolkata")


def all_meetings(client: TestClient) -> list[Any]:
    """Give the meetings of the example week of the test clock."""
    params = {"starts_at": "2026-12-27T18:30:00Z", "ends_at": "2027-01-03T18:30:00Z"}
    return client.get("/api/meetings", params=params).json()["meetings"]


def local(text: str) -> datetime:
    """Give a stored time as local time in Kolkata."""
    return datetime.fromisoformat(text).astimezone(KOLKATA)


# :::tst:::int:::
def test_fourteen_meetings_in_the_week_of_the_clock(example_client: TestClient) -> None:
    meetings = all_meetings(example_client)
    assert len(meetings) == 14
    days = [local(meeting["starts_at"]).strftime("%a %d") for meeting in meetings]
    assert (
        days == ["Mon 28"] * 3 + ["Tue 29"] * 3 + ["Wed 30"] * 3 + ["Thu 31"] * 3 + ["Fri 01"] * 2
    )


def test_first_meeting(example_client: TestClient) -> None:
    meeting = all_meetings(example_client)[0]
    assert meeting["title"] == "Monday planning"
    assert meeting["note"]
    assert meeting["room_id"] == 1
    assert local(meeting["starts_at"]).strftime("%H:%M") == "10:00"
    assert local(meeting["ends_at"]).strftime("%H:%M") == "11:00"


def test_example_follows_the_rules(example_client: TestClient) -> None:
    meetings = all_meetings(example_client)
    seats = {room["id"]: room["seats"] for room in example_client.get("/api/rooms").json()["rooms"]}
    for first, second in combinations(meetings, 2):
        if first["room_id"] is not None and first["room_id"] == second["room_id"]:
            assert first["ends_at"] <= second["starts_at"]
    for meeting in meetings:
        invitations = meeting["invitations"]
        assert invitations[0] == {"person_id": meeting["organiser_id"], "answer": "accepted"}
        if meeting["room_id"] is not None:
            needed = [item for item in invitations if item["answer"] != "declined"]
            assert len(needed) <= seats[meeting["room_id"]]


def test_answers_of_the_example(example_client: TestClient) -> None:
    found = {
        (meeting["title"], item["person_id"], item["answer"])
        for meeting in all_meetings(example_client)
        for item in meeting["invitations"]
        if item["answer"] != "accepted"
    }
    assert found == {
        ("Hiring sync", 1, "waiting"),
        ("Office move", 1, "declined"),
        ("Sprint demo", 5, "waiting"),
        ("Plan the first quarter", 1, "waiting"),
    }


def test_without_example_has_only_the_team(client: TestClient, database_path: Path) -> None:
    rows = table_rows(database_path)
    assert len(rows["people"]) == 5
    assert len(rows["rooms"]) == 3
    assert rows["meetings"] == []


@pytest.mark.parametrize("with_example", [True, False])
def test_second_start_keeps_the_data(
    database_path: Path, clock: FakeClock, with_example: bool
) -> None:
    create_app(database_path, clock, with_example=with_example)
    before = table_rows(database_path)
    create_app(database_path, FakeClock("2027-03-01T00:00:00Z"))
    assert table_rows(database_path) == before


def test_deleted_meetings_do_not_come_back(
    example_client: TestClient, clock: FakeClock, database_path: Path
) -> None:
    assert example_client.delete("/api/meetings/1?version=1").status_code == 204
    create_app(database_path, clock)
    assert len(table_rows(database_path)["meetings"]) == 20


def test_sunday_evening_in_utc_is_already_the_next_week(database_path: Path) -> None:
    create_app(database_path, FakeClock("2027-01-03T20:00:00Z"))
    starts = [row[5] for row in table_rows(database_path)["meetings"]]
    assert min(starts) == "2027-01-04T04:30:00Z"
