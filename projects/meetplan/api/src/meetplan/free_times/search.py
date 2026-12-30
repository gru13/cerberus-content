"""Intent: Search the times at which everyone is free in a room."""

from datetime import datetime, timedelta

from meetplan.free_times.schemas import Interval, PersonTimes, Suggestion
from meetplan.meetings.schemas import Meeting
from meetplan.team.schemas import Room

QUARTER = timedelta(minutes=15)

# ==================== HELPERS ====================


def _next_quarter(moment: datetime) -> datetime:
    """Give the first full quarter hour that is not before `moment`.

    Functional: A full quarter hour stays as it is.
    Technical: Takes away what is past the quarter, then adds one quarter.
    """
    past = timedelta(
        minutes=moment.minute % 15, seconds=moment.second, microseconds=moment.microsecond
    )
    return moment if not past else moment - past + QUARTER


def _is_free(person: PersonTimes, slot: Interval) -> bool:
    """Tell if the slot is inside one work time of a person and overlaps no busy time."""
    at_work = any(work.contains(slot) for work in person.working)
    return at_work and not any(busy.overlaps(slot) for busy in person.busy)


# ==================== CORE ====================


# :::bl:::
# smallest, then lowest
def free_room(
    slot: Interval, rooms: list[Room], meetings: list[Meeting], seats_needed: int
) -> Room | None:
    """Give the best room for the slot, if there is one.

    Functional: The smallest room with enough seats that no meeting uses during the slot.
    Of two rooms of the same size, the one with the lower id.
    Technical: Tries the rooms in that order.
    """
    taken = {
        meeting.room_id
        for meeting in meetings
        if slot.overlaps(Interval(starts_at=meeting.starts_at, ends_at=meeting.ends_at))
    }
    for room in sorted(rooms, key=lambda item: (item.seats, item.id)):
        if room.seats >= seats_needed and room.id not in taken:
            return room
    return None


# :::bl:::
def suggestions(
    window: Interval,
    now: datetime,
    length: timedelta,
    people: list[PersonTimes],
    rooms: list[Room],
    meetings: list[Meeting],
) -> list[Suggestion]:
    """Give the times of this length at which everyone is free and a room is free.

    Functional: Each starts at a full quarter hour, not before `now`. They do not overlap
    and are sorted by start.
    Technical: Walks through the window. After a find it goes on at its end, else one
    quarter later.
    Limits: At most 7 days, which is about 700 quarters.
    """
    found: list[Suggestion] = []
    start = _next_quarter(max(window.starts_at, now))
    # Why: `start + length` can leave the calendar, `ends_at - length` cannot.
    while start <= window.ends_at - length:
        slot = Interval(starts_at=start, ends_at=start + length)
        room = None
        if all(_is_free(person, slot) for person in people):
            room = free_room(slot, rooms, meetings, len(people))
        if room is None:
            start += QUARTER
        else:
            found.append(Suggestion(**slot.model_dump(), room_id=room.id))
            start = slot.ends_at
    return found
