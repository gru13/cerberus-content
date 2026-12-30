"""Intent: Test the pure steps of the search for a free time."""

from datetime import datetime, timedelta

import pytest

from meetplan.free_times.days import searched_days
from meetplan.free_times.schemas import BusyTime, FreeTimesInput, Interval, PersonTimes
from meetplan.free_times.search import free_room, suggestions
from meetplan.meetings.schemas import Meeting
from meetplan.team.schemas import Room

ROOMS = [
    Room(id=1, name="Large", seats=12),
    Room(id=2, name="Small", seats=4),
    Room(id=3, name="Middle", seats=8),
    Room(id=4, name="Small too", seats=4),
]


def moment(clock_time: str) -> datetime:
    """Give a time of Monday 2027-01-04 in UTC."""
    return datetime.fromisoformat(f"2027-01-04T{clock_time}:00Z")


def span(start: str, end: str) -> Interval:
    """Give the time between two times of that Monday."""
    return Interval(starts_at=moment(start), ends_at=moment(end))


def meeting_in(room_id: int, start: str, end: str) -> Meeting:
    """Give a meeting that uses a room."""
    return Meeting(
        id=room_id,
        version=1,
        title="Taken",
        note="",
        organiser_id=1,
        room_id=room_id,
        starts_at=moment(start),
        ends_at=moment(end),
        invitations=(),
    )


def starts(
    minutes: int, busy: list[Interval] | None = None, now: str = "00:00", work_end: str = "12:00"
) -> list[str]:
    """Give the suggested starts for one person who works from 09:00."""
    person = PersonTimes(
        person_id=1,
        working=[span("09:00", work_end)],
        busy=[BusyTime(**item.model_dump(), title="Busy") for item in busy or []],
    )
    found = suggestions(
        span("00:00", "23:45"), moment(now), timedelta(minutes=minutes), [person], ROOMS, []
    )
    return [item.starts_at.strftime("%H:%M") for item in found]


# :::tst:::unit:::
@pytest.mark.parametrize(
    ("needed", "taken", "room_id"),
    [
        (1, [], 2),
        (4, [2], 4),
        (4, [2, 4], 3),
        (5, [], 3),
        (5, [3], 1),
        (13, [], None),
        (1, [1, 2, 3, 4], None),
    ],
)
def test_smallest_free_room(needed: int, taken: list[int], room_id: int | None) -> None:
    meetings = [meeting_in(room, "09:00", "10:00") for room in taken]
    found = free_room(span("09:30", "10:30"), ROOMS, meetings, needed)
    assert (None if found is None else found.id) == room_id


def test_room_is_free_again_when_a_meeting_ends() -> None:
    found = free_room(span("10:00", "11:00"), ROOMS, [meeting_in(2, "09:00", "10:00")], 1)
    assert found == ROOMS[1]


def test_suggestions_follow_each_other() -> None:
    assert starts(60) == ["09:00", "10:00", "11:00"]


def test_exact_fit_of_the_free_gap() -> None:
    busy = [span("09:00", "10:00"), span("10:45", "12:00")]
    assert starts(45, busy) == ["10:00"]


def test_fifteen_minutes_longer_than_the_free_gap() -> None:
    busy = [span("09:00", "10:00"), span("10:45", "12:00")]
    assert starts(60, busy) == []


def test_search_goes_on_a_quarter_later_after_a_busy_time() -> None:
    assert starts(60, [span("09:00", "09:20")]) == ["09:30", "10:30"]


@pytest.mark.parametrize(
    ("now", "first"), [("10:00", "10:00"), ("10:07", "10:15"), ("10:46", "11:00")]
)
def test_not_before_now(now: str, first: str) -> None:
    assert starts(60, now=now)[0] == first


@pytest.mark.parametrize(
    ("day", "hours"), [("2027-03-28", 23), ("2026-10-25", 25), ("2027-01-04", 24)]
)
def test_searched_day_with_a_clock_change(day: str, hours: int) -> None:
    data = FreeTimesInput(
        person_ids=(1,), minutes=15, from_date=day, to_date=day, time_zone="Europe/Berlin"
    )
    window = searched_days(data).window
    assert window.ends_at - window.starts_at == timedelta(hours=hours)
