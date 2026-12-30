"""Intent: Give the API tests a clock that they control and apps on a new database."""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from meetplan.clock import Clock
from meetplan.factory import create_app

TABLES = ("people", "rooms", "series", "meetings", "invitations")


# :::tst:::hlp:::
class FakeClock(Clock):
    """A clock that shows the time that the test sets."""

    def __init__(self, text: str) -> None:
        self.time = datetime.fromisoformat(text)

    def now(self) -> datetime:
        return self.time


def meeting_input(**changes: object) -> dict[str, Any]:
    """Give the input of a meeting that works: Monday 10:00 to 11:00 UTC in Banyan."""
    data = {
        "title": "Planning",
        "note": "",
        "organiser_id": 1,
        "room_id": 1,
        "starts_at": "2026-12-28T10:00:00Z",
        "ends_at": "2026-12-28T11:00:00Z",
        "person_ids": [2, 3],
    }
    return data | changes


def create(client: TestClient, **changes: object) -> dict[str, Any]:
    """Create a meeting that must work, and give its answer."""
    response = client.post("/api/meetings", json=meeting_input(**changes))
    assert response.status_code == 201, response.text
    return response.json()


def change_input(meeting: dict[str, Any], **changes: object) -> dict[str, Any]:
    """Give the input that changes nothing in a meeting, apart from `changes`."""
    keys = ("title", "note", "room_id", "starts_at", "ends_at", "version")
    data = {key: meeting[key] for key in keys}
    data["person_ids"] = [item["person_id"] for item in meeting["invitations"]]
    return data | changes


def change(client: TestClient, meeting: dict[str, Any], **changes: object) -> dict[str, Any]:
    """Change a meeting in a way that must work, and give its answer."""
    response = client.put(f"/api/meetings/{meeting['id']}", json=change_input(meeting, **changes))
    assert response.status_code == 200, response.text
    return response.json()


def answers(meeting: dict[str, Any]) -> list[tuple[int, str]]:
    """Give the person and the answer of each invitation, in their order."""
    return [(item["person_id"], item["answer"]) for item in meeting["invitations"]]


def answer(
    client: TestClient, meeting: dict[str, Any], person_id: int, value: str
) -> dict[str, Any]:
    """Answer for a person in a way that must work, and give the meeting."""
    data = {"person_id": person_id, "answer": value, "version": meeting["version"]}
    response = client.put(f"/api/meetings/{meeting['id']}/answer", json=data)
    assert response.status_code == 200, response.text
    return response.json()


def table_rows(path: Path) -> dict[str, list[tuple[Any, ...]]]:
    """Read everything that is stored, to compare before and after a call."""
    connection = sqlite3.connect(path)
    try:
        return {
            name: connection.execute(f"SELECT * FROM {name} ORDER BY 1, 2").fetchall()  # noqa: S608
            for name in TABLES
        }
    finally:
        connection.close()


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock("2026-12-30T04:30:00Z")


@pytest.fixture
def database_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "meetplan.db"


@pytest.fixture
def client(database_path: Path, clock: FakeClock) -> TestClient:
    return TestClient(create_app(database_path, clock, with_example=False))


@pytest.fixture
def example_client(database_path: Path, clock: FakeClock) -> TestClient:
    return TestClient(create_app(database_path, clock))
