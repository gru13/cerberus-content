"""Intent: Test the search for meetings."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from conftest import FakeClock, create


def book(client: TestClient, title: str, day: str, **changes: object) -> None:
    """Create an online meeting of Asha from 10:00 to 11:00 UTC on a day."""
    values = {
        "title": title,
        "room_id": None,
        "person_ids": [],
        "starts_at": f"{day}T10:00:00Z",
        "ends_at": f"{day}T11:00:00Z",
    }
    create(client, **(values | changes))


def titles(client: TestClient, **params: object) -> list[str]:
    """Search, and give the titles that are found."""
    response = client.get("/api/search", params={k: str(v) for k, v in params.items()})
    assert response.status_code == 200, response.text
    return [meeting["title"] for meeting in response.json()["meetings"]]


# :::tst:::int:::
@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("", ["Ärger im Büro", "Straße planen"]),
        ("ärger", ["Ärger im Büro"]),
        ("BÜRO  ärg", ["Ärger im Büro"]),
        ("STRASSE", ["Straße planen"]),
        ("coffee", ["Ärger im Büro"]),
        ("ärger coffee", ["Ärger im Büro"]),
        ("ärger planen", []),
    ],
)
def test_words_in_title_or_note(client: TestClient, text: str, found: list[str]) -> None:
    book(client, "Ärger im Büro", "2027-01-04", note="Bring Coffee")
    book(client, "Straße planen", "2027-01-05")
    assert titles(client, text=text) == found


def test_filters_work_together(client: TestClient) -> None:
    book(client, "Plan A", "2027-01-04", person_ids=[2], room_id=1)
    book(client, "Plan B", "2027-01-05", person_ids=[2])
    book(client, "Plan C", "2027-01-06", room_id=1)
    assert titles(client, person=2) == ["Plan A", "Plan B"]
    assert titles(client, room=1) == ["Plan A", "Plan C"]
    assert titles(client, room="online") == ["Plan B"]
    assert titles(client, person=2, room=1, text="plan") == ["Plan A"]


def test_upcoming_and_past_at_the_moment_of_the_end(client: TestClient, clock: FakeClock) -> None:
    book(client, "First", "2027-01-04")
    book(client, "Second", "2027-01-05")
    clock.time = FakeClock("2027-01-04T10:59:00Z").time
    assert titles(client) == ["First", "Second"]
    assert titles(client, when="past") == []
    clock.time = FakeClock("2027-01-04T11:00:00Z").time
    assert titles(client) == ["Second"]
    assert titles(client, when="past") == ["First"]
    clock.time = FakeClock("2027-02-01T00:00:00Z").time
    assert titles(client, when="past") == ["Second", "First"]


@pytest.mark.parametrize(("count", "more"), [(50, False), (51, True)])
def test_at_most_fifty(client: TestClient, count: int, more: bool) -> None:
    for number in range(count):
        book(client, f"Meeting {number}", "2027-01-04")
    answer: dict[str, Any] = client.get("/api/search").json()
    assert len(answer["meetings"]) == 50
    assert answer["more"] is more


@pytest.mark.parametrize(
    ("params", "code", "field"),
    [
        ({"person": "9"}, "person.unknown", "person"),
        ({"room": "9"}, "room.unknown", "room"),
        ({"room": "Banyan"}, "room.unknown", "room"),
        ({"text": "x" * 81}, "input.invalid", "text"),
        ({"when": "now"}, "input.invalid", "when"),
        ({"person": "0"}, "input.invalid", "person"),
    ],
)
def test_refused_search(client: TestClient, params: dict[str, str], code: str, field: str) -> None:
    response = client.get("/api/search", params=params)
    assert response.status_code == 422
    assert response.json()["code"] == code
    assert list(response.json()["details"]) == [field]
