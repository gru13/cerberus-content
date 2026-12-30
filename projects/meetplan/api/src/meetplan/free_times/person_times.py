"""Intent: Find when one person works or is busy."""

from datetime import date, time, timedelta
from zoneinfo import ZoneInfo

from meetplan.free_times.schemas import BusyTime, Interval, PersonTimes, SearchedDays
from meetplan.meetings.schemas import Meeting
from meetplan.team.schemas import Person
from meetplan.times import local_moment

SATURDAY = 5

# ==================== HELPERS ====================


def _cut(time_span: Interval, window: Interval) -> Interval | None:
    """Give the part of a time that is inside the window, if there is one.

    Functional: A time that only touches the window has no part in it.
    Technical: The later start and the earlier end.
    """
    if not time_span.overlaps(window):
        return None
    return Interval(
        starts_at=max(time_span.starts_at, window.starts_at),
        ends_at=min(time_span.ends_at, window.ends_at),
    )


def _work_time(person: Person, first_day: date, offset: int) -> Interval | None:
    """Give the work time of a person on one of the person's own local days.

    Functional: None on Saturday and Sunday, and on a day outside of the calendar.
    Technical: Start and end become UTC on their own, so a clock change counts.
    """
    zone = ZoneInfo(person.time_zone)
    try:
        day = first_day + timedelta(days=offset)
        starts_at = local_moment(day, time.fromisoformat(person.work_start), zone)
        ends_at = local_moment(day, time.fromisoformat(person.work_end), zone)
    except OverflowError:
        return None
    if day.weekday() >= SATURDAY:
        return None
    return Interval(starts_at=starts_at, ends_at=ends_at)


def _working(person: Person, days: SearchedDays) -> list[Interval]:
    """Give the work times of a person inside the searched time.

    Functional: In the order of time.
    Technical: Zones are at most 26 hours apart, so one more day on each side is enough.
    """
    offsets = range(-1, days.day_count + 1)
    work_times = (_work_time(person, days.first_day, offset) for offset in offsets)
    cut_times = (_cut(found, days.window) for found in work_times if found is not None)
    return [found for found in cut_times if found is not None]


def _busy(person_id: int, meetings: list[Meeting], window: Interval) -> list[BusyTime]:
    """Give the meetings that keep a person busy, cut to the window.

    Functional: A declined meeting does not count; a waiting one does.
    Technical: Keeps the order of `meetings`, which are sorted by start.
    """
    found: list[BusyTime] = []
    for meeting in meetings:
        takes_part = any(
            item.person_id == person_id and item.answer != "declined"
            for item in meeting.invitations
        )
        part = _cut(Interval(starts_at=meeting.starts_at, ends_at=meeting.ends_at), window)
        if takes_part and part is not None:
            found.append(BusyTime(**part.model_dump(), title=meeting.title))
    return found


# ==================== CORE ====================


# :::bl:::
def person_times(person: Person, days: SearchedDays, meetings: list[Meeting]) -> PersonTimes:
    """Give the work times and the busy times of one person in the searched time.

    Functional: These are the times that the answer shows.
    Technical: `meetings` are those that overlap the searched time.
    """
    return PersonTimes(
        person_id=person.id,
        working=_working(person, days),
        busy=_busy(person.id, meetings, days.window),
    )
