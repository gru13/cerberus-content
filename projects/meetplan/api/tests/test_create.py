"""Intent: Test a new meeting: what is saved and what is refused."""

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from conftest import answers, create, meeting_input, table_rows


# :::tst:::int:::
def test_new_meeting(client: TestClient) -> None:
    meeting = create(client, title="  Planning  ", note="Goals", person_ids=[3, 2])
    assert meeting == {
        "id": 1,
        "title": "Planning",
        "note": "Goals",
        "organiser_id": 1,
        "room_id": 1,
        "starts_at": "2026-12-28T10:00:00Z",
        "ends_at": "2026-12-28T11:00:00Z",
        "version": 1,
        "series_id": None,
        "changed_alone": False,
        "invitations": [
            {"person_id": 1, "answer": "accepted"},
            {"person_id": 2, "answer": "waiting"},
            {"person_id": 3, "answer": "waiting"},
        ],
    }
    assert client.get("/api/meetings/1").json() == meeting


def test_organiser_is_first_and_accepted(client: TestClient) -> None:
    meeting = create(client, organiser_id=4, person_ids=[4, 1])
    assert answers(meeting) == [(4, "accepted"), (1, "waiting")]


def test_time_with_offset_is_stored_in_utc(client: TestClient) -> None:
    meeting = create(
        client, starts_at="2026-12-28T10:00:00+05:30", ends_at="2026-12-28T11:00:00+05:30"
    )
    assert meeting["starts_at"] == "2026-12-28T04:30:00Z"
    assert meeting["ends_at"] == "2026-12-28T05:30:00Z"


@pytest.mark.parametrize("ends_at", ["2026-12-28T10:15:00Z", "2026-12-28T22:00:00Z"])
def test_shortest_and_longest_length(client: TestClient, ends_at: str) -> None:
    assert create(client, ends_at=ends_at)["ends_at"] == ends_at


@pytest.mark.parametrize(
    "ends_at",
    [
        "2026-12-28T10:14:00Z",
        "2026-12-28T22:01:00Z",
        "2026-12-28T09:00:00Z",
    ],
)
def test_wrong_length(client: TestClient, database_path: Path, ends_at: str) -> None:
    before = table_rows(database_path)
    response = client.post("/api/meetings", json=meeting_input(ends_at=ends_at))
    assert response.status_code == 422
    assert response.json()["code"] == "meeting.length_invalid"
    assert list(response.json()["details"]) == ["ends_at"]
    assert table_rows(database_path) == before


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"title": "   "}, "title"),
        ({"title": "x" * 81}, "title"),
        ({"title": "\ud800"}, "title"),
        ({"note": "x" * 501}, "note"),
        ({"starts_at": "2026-12-28T10:00:00"}, "starts_at"),
        ({"starts_at": "2026-12-28T10:00:30Z"}, "starts_at"),
        ({"ends_at": "2026-12-28T11:00:00.5Z"}, "ends_at"),
        ({"starts_at": "0001-01-01T00:00:00+05:00"}, "starts_at"),
        ({"ends_at": "9999-12-31T23:00:00-05:00"}, "ends_at"),
        ({"person_ids": [2, 2]}, "person_ids"),
        ({"person_ids": list(range(1, 102))}, "person_ids"),
        ({"organiser_id": 2**63}, "organiser_id"),
        ({"colour": "red"}, "colour"),
    ],
)
def test_input_that_does_not_fit(
    client: TestClient, database_path: Path, changes: dict[str, Any], field: str
) -> None:
    before = table_rows(database_path)
    # `json.dumps` of the test client cannot send a lone surrogate, so build the text here.
    body = json.dumps(meeting_input(**changes))
    response = client.post(
        "/api/meetings", content=body, headers={"content-type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["code"] == "input.invalid"
    assert list(response.json()["details"]) == [field]
    assert table_rows(database_path) == before


@pytest.mark.parametrize("field", ["note", "room_id"])
def test_missing_field(client: TestClient, field: str) -> None:
    data = meeting_input()
    del data[field]
    response = client.post("/api/meetings", json=data)
    assert response.status_code == 422
    assert list(response.json()["details"]) == [field]


@pytest.mark.parametrize(
    ("changes", "code", "field"),
    [
        ({"organiser_id": 9}, "person.unknown", "organiser_id"),
        ({"person_ids": [2, 9]}, "person.unknown", "person_ids"),
        ({"room_id": 9}, "room.unknown", "room_id"),
    ],
)
def test_unknown_person_or_room(
    client: TestClient, database_path: Path, changes: dict[str, Any], code: str, field: str
) -> None:
    before = table_rows(database_path)
    response = client.post("/api/meetings", json=meeting_input(**changes))
    assert response.status_code == 422
    assert response.json()["code"] == code
    assert list(response.json()["details"]) == [field]
    assert table_rows(database_path) == before


@pytest.mark.parametrize(
    ("start", "end"),
    [("09:30", "10:30"), ("10:30", "11:30"), ("09:00", "12:00")],
)
def test_room_is_taken(client: TestClient, database_path: Path, start: str, end: str) -> None:
    create(client, title="Workshop", room_id=2)
    before = table_rows(database_path)
    data = meeting_input(
        room_id=2, starts_at=f"2026-12-28T{start}:00Z", ends_at=f"2026-12-28T{end}:00Z"
    )
    response = client.post("/api/meetings", json=data)
    assert response.status_code == 409
    assert response.json()["code"] == "room.taken"
    assert response.json()["details"] == {"room_id": 'Studio is taken by "Workshop" at this time.'}
    assert table_rows(database_path) == before


@pytest.mark.parametrize(("start", "end"), [("09:00", "10:00"), ("11:00", "12:00")])
def test_touching_meetings_are_allowed(client: TestClient, start: str, end: str) -> None:
    create(client)
    create(client, starts_at=f"2026-12-28T{start}:00Z", ends_at=f"2026-12-28T{end}:00Z")


@pytest.mark.parametrize("room_id", [2, None])
def test_same_time_in_another_room_or_online(client: TestClient, room_id: int | None) -> None:
    create(client)
    create(client, room_id=room_id)


def test_online_meetings_never_clash_and_need_no_seats(client: TestClient) -> None:
    create(client, room_id=None, person_ids=[2, 3, 4, 5])
    create(client, room_id=None, person_ids=[2, 3, 4, 5])


def test_room_with_exactly_enough_seats(client: TestClient) -> None:
    create(client, room_id=3, person_ids=[2, 3, 4])


def test_room_too_small(client: TestClient, database_path: Path) -> None:
    before = table_rows(database_path)
    data = meeting_input(room_id=3, person_ids=[2, 3, 4, 5])
    response = client.post("/api/meetings", json=data)
    assert response.status_code == 409
    assert response.json()["code"] == "room.too_small"
    assert response.json()["details"] == {"room_id": "Neem has 4 seats, but 5 people are invited."}
    assert table_rows(database_path) == before


def test_taken_room_is_told_before_too_few_seats(client: TestClient) -> None:
    create(client, room_id=3)
    data = meeting_input(room_id=3, person_ids=[2, 3, 4, 5])
    assert client.post("/api/meetings", json=data).json()["code"] == "room.taken"


def test_unknown_person_is_told_before_a_taken_room(client: TestClient) -> None:
    create(client)
    response = client.post("/api/meetings", json=meeting_input(person_ids=[9]))
    assert response.json()["code"] == "person.unknown"


def test_a_person_may_have_two_meetings_at_once(client: TestClient) -> None:
    create(client)
    create(client, room_id=2)
