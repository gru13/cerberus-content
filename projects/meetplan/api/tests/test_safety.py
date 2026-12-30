"""Intent: Test that a write is safe: all or nothing, one at a time."""

import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import FakeClock, change_input, create, meeting_input, table_rows
from meetplan.errors import DatabaseFailedError
from meetplan.factory import create_app


def break_invitations(path: Path) -> None:
    """Make every insert of an invitation fail, which is the last step of a save."""
    connection = sqlite3.connect(path)
    connection.execute(
        "CREATE TRIGGER no_insert BEFORE INSERT ON invitations BEGIN SELECT RAISE(ABORT, 'no'); END"
    )
    connection.close()


# :::tst:::int:::
def test_failed_create_saves_no_part(client: TestClient, database_path: Path) -> None:
    before = table_rows(database_path)
    break_invitations(database_path)
    response = client.post("/api/meetings", json=meeting_input())
    assert response.status_code == 503
    assert response.json()["code"] == "database.failed"
    assert table_rows(database_path) == before


def test_failed_change_saves_no_part(client: TestClient, database_path: Path) -> None:
    meeting = create(client)
    before = table_rows(database_path)
    break_invitations(database_path)
    response = client.put("/api/meetings/1", json=change_input(meeting, title="Other"))
    assert response.status_code == 503
    assert table_rows(database_path) == before


def test_two_bookings_of_one_room_at_once(database_path: Path, clock: FakeClock) -> None:
    app = create_app(database_path, clock, with_example=False)
    barrier = threading.Barrier(2, timeout=10)

    def book_once(_: int) -> int:
        client = TestClient(app)
        barrier.wait()
        return client.post("/api/meetings", json=meeting_input()).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(book_once, range(2)))
    assert statuses == [201, 409]
    assert len(table_rows(database_path)["meetings"]) == 1


def test_two_starts_at_once_make_the_example_once(database_path: Path, clock: FakeClock) -> None:
    barrier = threading.Barrier(4, timeout=10)

    def start(_: int) -> None:
        barrier.wait()
        create_app(database_path, clock)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(start, range(4)))
    rows = table_rows(database_path)
    assert len(rows["people"]) == 5
    assert len(rows["meetings"]) == 21


def test_failed_first_start_saves_nothing(database_path: Path, clock: FakeClock) -> None:
    create_app(database_path, clock, with_example=False)
    connection = sqlite3.connect(database_path)
    with connection:
        connection.execute("DELETE FROM people")
        connection.execute("DELETE FROM rooms")
    connection.close()
    break_invitations(database_path)
    with pytest.raises(DatabaseFailedError):
        create_app(database_path, clock)
    assert all(rows == [] for rows in table_rows(database_path).values())
