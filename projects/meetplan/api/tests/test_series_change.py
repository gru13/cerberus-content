"""Intent: Test a change and a delete of a meeting of a repeat with the later ones."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from conftest import answer, answers, change, create, table_rows
from series_calls import change_series, create_series, series_change, stored


def four(client: TestClient) -> list[dict[str, Any]]:
    """Create the four Mondays of one repeat."""
    return create_series(client)["meetings"]


def later_time(meeting: dict[str, Any]) -> dict[str, str]:
    """Give a time of 12:00 to 13:30 UTC on the date of a meeting."""
    day = meeting["starts_at"][:10]
    return {"starts_at": f"{day}T12:00:00Z", "ends_at": f"{day}T13:30:00Z"}


def times(client: TestClient, meetings: list[dict[str, Any]]) -> list[str]:
    """Give the stored start time of each meeting."""
    return [stored(client, meeting["id"])["starts_at"][11:16] for meeting in meetings]


# :::tst:::int:::
def test_change_of_one_marks_it_and_leaves_the_others(client: TestClient) -> None:
    meetings = four(client)
    changed = change(client, meetings[1], title="Only this")
    assert changed["changed_alone"] is True
    assert changed["series_id"] == 1
    assert [stored(client, m["id"]) for m in (meetings[0], *meetings[2:])] == [
        meetings[0],
        *meetings[2:],
    ]


def test_answer_does_not_mark_as_changed_alone(client: TestClient) -> None:
    meetings = four(client)
    assert answer(client, meetings[0], 2, "accepted")["changed_alone"] is False
    assert answers(stored(client, meetings[1]["id"]))[1] == (2, "waiting")


@pytest.mark.parametrize("index", [0, 1, 3])
def test_change_this_and_later(client: TestClient, index: int) -> None:
    meetings = four(client)
    chosen = meetings[index]
    result = change_series(client, chosen, title="New", **later_time(chosen))
    assert result["start_time"] == "17:30"
    assert result["minutes"] == 90
    assert [m["id"] for m in result["meetings"]] == [m["id"] for m in meetings[index:]]
    assert times(client, meetings) == ["10:00"] * index + ["12:00"] * (4 - index)
    assert {m["version"] for m in result["meetings"]} == {2}
    assert {m["series_id"] for m in result["meetings"]} == {result["id"]}
    assert result["id"] == (1 if index == 0 else 2)


def test_split_keeps_the_old_series_until_the_day_before(client: TestClient) -> None:
    meetings = four(client)
    change_series(client, meetings[2], **later_time(meetings[2]))
    old = client.get("/api/series/1").json()
    new = client.get("/api/series/2").json()
    assert (old["last_date"], old["start_time"], old["minutes"]) == ("2027-01-10", "15:30", 60)
    assert (new["last_date"], new["start_time"], new["minutes"]) == ("2027-01-18", "17:30", 90)
    assert new["days"] == old["days"]
    assert stored(client, meetings[1]["id"]) == meetings[1]
    second = change_series(client, stored(client, meetings[3]["id"]), title="Again")
    assert second["id"] == 3
    assert client.get("/api/series/2").json()["last_date"] == "2027-01-17"


def test_changed_alone_meetings_are_left(client: TestClient) -> None:
    meetings = four(client)
    before = change(client, meetings[0], title="Before")
    after = change(client, meetings[2], title="After")
    result = change_series(client, meetings[1], title="New")
    assert [m["id"] for m in result["meetings"]] == [meetings[1]["id"], meetings[3]["id"]]
    assert stored(client, before["id"]) == before
    assert stored(client, after["id"]) == after | {"series_id": 2}


def test_chosen_changed_alone_meeting_is_changed(client: TestClient) -> None:
    chosen = change(client, four(client)[1], title="Alone")
    result = change_series(client, chosen, title="New")
    assert result["meetings"][0]["changed_alone"] is False
    assert {m["title"] for m in result["meetings"]} == {"New"}


def test_answers_per_date(client: TestClient) -> None:
    meetings = four(client)
    answer(client, meetings[0], 2, "accepted")
    answer(client, meetings[1], 3, "declined")
    result = change_series(client, meetings[0], title="New", person_ids=[2, 3, 4])
    found = [answers(m)[1:] for m in result["meetings"][:2]]
    assert found == [
        [(2, "accepted"), (3, "waiting"), (4, "waiting")],
        [(2, "waiting"), (3, "declined"), (4, "waiting")],
    ]
    chosen = result["meetings"][0]
    moved = change_series(client, chosen, **later_time(chosen))
    assert {a for m in moved["meetings"] for _, a in answers(m)[1:]} == {"waiting"}


def test_new_time_is_local_over_a_clock_change(client: TestClient) -> None:
    meetings = create_series(
        client,
        organiser_id=5,
        starts_at="2027-03-22T09:00:00Z",
        ends_at="2027-03-22T10:00:00Z",
        last_date="2027-03-29",
    )["meetings"]
    result = change_series(
        client, meetings[0], starts_at="2027-03-22T13:00:00Z", ends_at="2027-03-22T14:00:00Z"
    )
    assert [m["starts_at"][11:16] for m in result["meetings"]] == ["13:00", "12:00"]


@pytest.mark.parametrize(
    ("changes", "status", "code"),
    [
        ({"version": 2}, 409, "meeting.changed"),
        ({"meeting_id": 99}, 404, "series.not_found"),
        (
            {"starts_at": "2027-01-05T10:00:00Z", "ends_at": "2027-01-05T11:00:00Z"},
            422,
            "series.date_moved",
        ),
        ({"ends_at": "2027-01-04T10:05:00Z"}, 422, "meeting.length_invalid"),
        ({"person_ids": [9]}, 422, "person.unknown"),
        ({"room_id": 9}, 422, "room.unknown"),
        ({"room_id": 3, "person_ids": [2, 3, 4, 5]}, 409, "room.too_small"),
        ({"room_id": 2}, 409, "series.room_taken"),
    ],
)
def test_refused_change_changes_nothing(
    client: TestClient, database_path: Path, changes: dict[str, Any], status: int, code: str
) -> None:
    meetings = four(client)
    create(client, room_id=2, starts_at="2027-01-11T10:00:00Z", ends_at="2027-01-11T11:00:00Z")
    before = table_rows(database_path)
    response = client.put("/api/series/1", json=series_change(meetings[1], **changes))
    assert response.status_code == status
    assert response.json()["code"] == code
    assert table_rows(database_path) == before


def test_meeting_of_another_series(client: TestClient) -> None:
    meetings = four(client)
    other = create_series(client, room_id=2)["meetings"][0]
    response = client.put("/api/series/1", json=series_change(other))
    assert response.json()["code"] == "series.not_found"
    response = client.put("/api/series/7", json=series_change(meetings[0]))
    assert response.json()["code"] == "series.not_found"


def test_delete_this_and_later(client: TestClient, database_path: Path) -> None:
    meetings = four(client)
    kept = change(client, meetings[3], title="Alone")
    response = client.delete(f"/api/series/1?meeting_id={meetings[1]['id']}&version=1")
    assert response.status_code == 204
    left = [row[0] for row in table_rows(database_path)["meetings"]]
    assert left == [meetings[0]["id"], kept["id"]]
    assert stored(client, kept["id"]) == kept
    assert client.get("/api/series/1").json()["last_date"] == "2027-01-03"


def test_delete_from_the_first_removes_the_series(client: TestClient, database_path: Path) -> None:
    meetings = four(client)
    client.delete(f"/api/series/1?meeting_id={meetings[0]['id']}&version=1")
    rows = table_rows(database_path)
    assert rows["series"] == rows["meetings"] == rows["invitations"] == []


def test_delete_of_single_meetings(client: TestClient, database_path: Path) -> None:
    meetings = four(client)
    for number, meeting in enumerate(meetings, start=1):
        assert client.delete(f"/api/meetings/{meeting['id']}?version=1").status_code == 204
        assert len(table_rows(database_path)["meetings"]) == 4 - number
        assert len(table_rows(database_path)["series"]) == (1 if number < 4 else 0)


@pytest.mark.parametrize(
    ("query", "status", "code"),
    [
        ("meeting_id=1&version=2", 409, "meeting.changed"),
        ("meeting_id=9&version=1", 404, "series.not_found"),
        ("version=1", 422, "input.invalid"),
    ],
)
def test_refused_delete_changes_nothing(
    client: TestClient, database_path: Path, query: str, status: int, code: str
) -> None:
    four(client)
    before = table_rows(database_path)
    response = client.delete(f"/api/series/1?{query}")
    assert response.status_code == status
    assert response.json()["code"] == code
    assert table_rows(database_path) == before


def test_change_from_a_meeting_after_the_end_of_its_series(client: TestClient) -> None:
    meetings = four(client)
    alone = change(client, meetings[3], title="Alone")
    client.delete(f"/api/series/1?meeting_id={meetings[1]['id']}&version=1")
    result = change_series(client, alone, title="New")
    assert result["last_date"] == "2027-01-18"
    assert client.get("/api/series/1").json()["last_date"] == "2027-01-03"
