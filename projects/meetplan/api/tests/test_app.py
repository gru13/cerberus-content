"""Intent: Test the app itself: the team, the error answers, and a broken database."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import FakeClock
from meetplan.errors import DatabaseFailedError
from meetplan.factory import create_app


# :::tst:::int:::
def test_people_are_listed_in_the_order_of_their_ids(client: TestClient) -> None:
    people = client.get("/api/people").json()["people"]
    assert [person["name"] for person in people] == ["Asha", "Meera", "Ravi", "Tom", "Lena"]
    assert people[3] == {
        "id": 4,
        "name": "Tom",
        "time_zone": "Europe/London",
        "work_start": "09:00",
        "work_end": "17:00",
    }


def test_rooms_are_listed_in_the_order_of_their_ids(client: TestClient) -> None:
    assert client.get("/api/rooms").json() == {
        "rooms": [
            {"id": 1, "name": "Banyan", "seats": 8},
            {"id": 2, "name": "Studio", "seats": 12},
            {"id": 3, "name": "Neem", "seats": 4},
        ]
    }


def test_unknown_address(client: TestClient) -> None:
    response = client.get("/api/nothing")
    assert response.status_code == 404
    assert response.json() == {
        "code": "http.not_found",
        "message": "This address does not exist.",
        "details": {},
    }


def test_unknown_method_names_the_allowed_ones(client: TestClient) -> None:
    response = client.post("/api/people")
    assert response.status_code == 405
    assert response.json()["code"] == "http.method_not_allowed"
    assert "GET" in response.headers["allow"]


def test_broken_file_gives_database_failed(client: TestClient, database_path: Path) -> None:
    database_path.write_bytes(b"this is not a database")
    response = client.get("/api/people")
    assert response.status_code == 503
    assert response.json()["code"] == "database.failed"


def test_database_in_a_place_that_is_a_file(tmp_path: Path, clock: FakeClock) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x")
    with pytest.raises(DatabaseFailedError):
        create_app(blocker / "meetplan.db", clock)
