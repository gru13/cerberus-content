"""Intent: Test a change and a delete of a meeting."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from conftest import answer, answers, change, change_input, create, table_rows


def answered(client: TestClient) -> dict[str, Any]:
    """Create a meeting where person 2 accepted and person 3 declined."""
    meeting = create(client)
    answer(client, meeting, 2, "accepted")
    return answer(client, meeting, 3, "declined")


# :::tst:::int:::
@pytest.mark.parametrize(
    "changes", [{"title": "Other"}, {"note": "Other"}, {"room_id": 2}, {"room_id": None}]
)
def test_change_without_new_time_keeps_answers(client: TestClient, changes: dict[str, Any]) -> None:
    meeting = answered(client)
    changed = change(client, meeting, **changes)
    assert changed == meeting | changes | {"version": 2}
    assert client.get("/api/meetings/1").json() == changed


@pytest.mark.parametrize(
    "changes",
    [{"starts_at": "2026-12-28T10:15:00Z"}, {"ends_at": "2026-12-28T11:15:00Z"}],
)
def test_new_time_makes_everyone_but_the_organiser_wait(
    client: TestClient, changes: dict[str, Any]
) -> None:
    changed = change(client, answered(client), **changes)
    assert answers(changed) == [(1, "accepted"), (2, "waiting"), (3, "waiting")]


def test_same_time_in_another_zone_keeps_answers(client: TestClient) -> None:
    meeting = answered(client)
    changed = change(client, meeting, starts_at="2026-12-28T15:30:00+05:30")
    assert answers(changed) == answers(meeting)


def test_added_and_removed_people(client: TestClient) -> None:
    changed = change(client, answered(client), person_ids=[5, 3])
    assert answers(changed) == [(1, "accepted"), (3, "declined"), (5, "waiting")]


def test_organiser_stays_when_left_out(client: TestClient) -> None:
    changed = change(client, create(client, organiser_id=4), person_ids=[])
    assert changed["organiser_id"] == 4
    assert answers(changed) == [(4, "accepted")]


def test_declined_people_need_no_seat(client: TestClient) -> None:
    meeting = answered(client)
    changed = change(client, meeting, room_id=3, person_ids=[2, 3, 4, 5])
    assert changed["room_id"] == 3


def test_new_time_counts_declined_people_again(client: TestClient, database_path: Path) -> None:
    meeting = change(client, answered(client), room_id=3, person_ids=[2, 3, 4, 5])
    before = table_rows(database_path)
    data = change_input(meeting, starts_at="2026-12-28T10:30:00Z")
    response = client.put("/api/meetings/1", json=data)
    assert response.json()["code"] == "room.too_small"
    assert table_rows(database_path) == before


def test_own_room_never_clashes_with_itself(client: TestClient) -> None:
    changed = change(client, create(client), ends_at="2026-12-28T11:30:00Z")
    assert changed["ends_at"] == "2026-12-28T11:30:00Z"


def test_each_change_adds_one_to_the_version(client: TestClient) -> None:
    meeting = change(client, change(client, create(client), title="Two"), title="Three")
    assert meeting["version"] == 3


@pytest.mark.parametrize(
    ("changes", "status", "code"),
    [
        ({"version": 2}, 409, "meeting.changed"),
        ({"version": 2, "person_ids": [9]}, 409, "meeting.changed"),
        ({"person_ids": [9]}, 422, "person.unknown"),
        ({"room_id": 9}, 422, "room.unknown"),
        ({"room_id": 2}, 409, "room.taken"),
        ({"room_id": 3, "person_ids": [2, 3, 4, 5]}, 409, "room.too_small"),
        ({"ends_at": "2026-12-28T10:05:00Z"}, 422, "meeting.length_invalid"),
        ({"organiser_id": 2}, 422, "input.invalid"),
    ],
)
def test_refused_change_changes_nothing(
    client: TestClient, database_path: Path, changes: dict[str, Any], status: int, code: str
) -> None:
    meeting = create(client)
    create(client, title="Other", room_id=2)
    before = table_rows(database_path)
    response = client.put("/api/meetings/1", json=change_input(meeting, **changes))
    assert response.status_code == status
    assert response.json()["code"] == code
    assert table_rows(database_path) == before


def test_change_of_a_meeting_that_does_not_exist(client: TestClient) -> None:
    data = change_input(create(client), version=5)
    response = client.put("/api/meetings/7", json=data)
    assert response.status_code == 404
    assert response.json()["code"] == "meeting.not_found"


def test_delete_removes_the_meeting_and_invitations(
    client: TestClient, database_path: Path
) -> None:
    create(client)
    response = client.delete("/api/meetings/1?version=1")
    assert response.status_code == 204
    assert response.content == b""
    rows = table_rows(database_path)
    assert rows["meetings"] == []
    assert rows["invitations"] == []
    assert client.get("/api/meetings/1").json()["code"] == "meeting.not_found"


def test_id_of_a_deleted_meeting_is_not_used_again(client: TestClient) -> None:
    create(client)
    client.delete("/api/meetings/1?version=1")
    assert create(client)["id"] == 2


@pytest.mark.parametrize(
    ("address", "status", "code"),
    [
        ("/api/meetings/1?version=2", 409, "meeting.changed"),
        ("/api/meetings/2?version=1", 404, "meeting.not_found"),
        ("/api/meetings/1", 422, "input.invalid"),
        ("/api/meetings/1?version=0", 422, "input.invalid"),
        (f"/api/meetings/{2**63}?version=1", 422, "input.invalid"),
    ],
)
def test_refused_delete_changes_nothing(
    client: TestClient, database_path: Path, address: str, status: int, code: str
) -> None:
    create(client)
    before = table_rows(database_path)
    response = client.delete(address)
    assert response.status_code == status
    assert response.json()["code"] == code
    assert table_rows(database_path) == before
