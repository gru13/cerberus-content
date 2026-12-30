"""Intent: Test the answer of an invited person."""

import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from conftest import FakeClock, answer, answers, change, create, table_rows
from meetplan.factory import create_app


def answer_input(**changes: object) -> dict[str, Any]:
    """Give the input of an answer that works for person 2."""
    return {"person_id": 2, "answer": "accepted", "version": 1} | changes


def one_free_seat(client: TestClient) -> dict[str, Any]:
    """Make a meeting in Neem with one free seat, where persons 2 and 3 declined."""
    meeting = create(client, room_id=3, person_ids=[2, 3, 4])
    answer(client, meeting, 2, "declined")
    meeting = answer(client, meeting, 3, "declined")
    return change(client, meeting, person_ids=[2, 3, 4, 5])


# :::tst:::int:::
@pytest.mark.parametrize("value", ["accepted", "declined"])
def test_answer_keeps_the_version_and_the_others(client: TestClient, value: str) -> None:
    meeting = create(client)
    answered = answer(client, meeting, 2, value)
    assert answers(answered) == [(1, "accepted"), (2, value), (3, "waiting")]
    assert answered == meeting | {"invitations": answered["invitations"]}
    assert client.get("/api/meetings/1").json() == answered


def test_same_answer_again_changes_nothing(client: TestClient, database_path: Path) -> None:
    meeting = create(client)
    answer(client, meeting, 2, "declined")
    before = table_rows(database_path)
    answer(client, meeting, 2, "declined")
    assert table_rows(database_path) == before


@pytest.mark.parametrize(
    ("changes", "status", "code"),
    [
        ({"version": 2}, 409, "meeting.changed"),
        ({"version": 2, "person_id": 5}, 409, "meeting.changed"),
        ({"person_id": 5}, 409, "answer.not_invited"),
        ({"person_id": 99}, 409, "answer.not_invited"),
        ({"person_id": 1}, 409, "answer.organiser"),
        ({"person_id": 1, "answer": "declined"}, 409, "answer.organiser"),
        ({"answer": "waiting"}, 422, "input.invalid"),
        ({"person_id": 0}, 422, "input.invalid"),
        ({"version": None}, 422, "input.invalid"),
    ],
)
def test_refused_answer_changes_nothing(
    client: TestClient, database_path: Path, changes: dict[str, Any], status: int, code: str
) -> None:
    create(client)
    before = table_rows(database_path)
    response = client.put("/api/meetings/1/answer", json=answer_input(**changes))
    assert response.status_code == status
    assert response.json()["code"] == code
    assert table_rows(database_path) == before


def test_not_invited_names_the_field(client: TestClient) -> None:
    create(client)
    response = client.put("/api/meetings/1/answer", json=answer_input(person_id=5))
    assert list(response.json()["details"]) == ["person_id"]


def test_answer_for_a_meeting_that_does_not_exist(client: TestClient) -> None:
    response = client.put("/api/meetings/1/answer", json=answer_input(version=7))
    assert response.status_code == 404
    assert response.json()["code"] == "meeting.not_found"


def test_answer_after_a_change_needs_the_new_version(client: TestClient) -> None:
    change(client, create(client), title="Other")
    response = client.put("/api/meetings/1/answer", json=answer_input())
    assert response.json()["code"] == "meeting.changed"


def test_declined_person_takes_the_free_seat(client: TestClient) -> None:
    meeting = answer(client, one_free_seat(client), 2, "accepted")
    assert (2, "accepted") in answers(meeting)


def test_accept_without_a_free_seat(client: TestClient, database_path: Path) -> None:
    meeting = answer(client, one_free_seat(client), 2, "accepted")
    before = table_rows(database_path)
    data = answer_input(person_id=3, version=meeting["version"])
    response = client.put("/api/meetings/1/answer", json=data)
    assert response.status_code == 409
    assert response.json()["code"] == "room.too_small"
    assert response.json()["details"] == {"room_id": "Neem has 4 seats, but 5 people are invited."}
    assert table_rows(database_path) == before


def test_full_room_still_takes_a_decline_and_a_repeated_accept(client: TestClient) -> None:
    meeting = create(client, room_id=3, person_ids=[2, 3, 4])
    answer(client, meeting, 2, "accepted")
    answer(client, meeting, 2, "accepted")
    answer(client, meeting, 3, "declined")


def test_online_meeting_needs_no_seat(client: TestClient) -> None:
    meeting = create(client, room_id=None, person_ids=[2, 3, 4, 5])
    answer(client, meeting, 2, "declined")
    answer(client, meeting, 2, "accepted")


def test_new_time_after_an_accept_waits_again(client: TestClient) -> None:
    meeting = answer(client, create(client), 2, "accepted")
    changed = change(client, meeting, ends_at="2026-12-28T11:30:00Z")
    assert (2, "waiting") in answers(changed)


def test_two_accept_the_last_seat_at_once(database_path: Path, clock: FakeClock) -> None:
    app = create_app(database_path, clock, with_example=False)
    version = one_free_seat(TestClient(app))["version"]
    barrier = threading.Barrier(2, timeout=10)

    def accept(person_id: int) -> int:
        client = TestClient(app)
        barrier.wait()
        data = answer_input(person_id=person_id, version=version)
        return client.put("/api/meetings/1/answer", json=data).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(accept, [2, 3]))
    assert statuses == [200, 409]
    seated = [row for row in table_rows(database_path)["invitations"] if row[2] != "declined"]
    assert len(seated) == 4
