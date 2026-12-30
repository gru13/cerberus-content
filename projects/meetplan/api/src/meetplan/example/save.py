"""Intent: Save the example data in an empty database."""

import sqlite3
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from meetplan.example import data, team
from meetplan.meetings import store
from meetplan.meetings.schemas import Answer, Booking, Invitation
from meetplan.series import store as series_store
from meetplan.series.dates import times_on
from meetplan.series.schemas import Repeat
from meetplan.team import store as team_store

# ==================== HELPERS ====================


def _booking_of(example: data.ExampleMeeting, monday: date) -> Booking:
    """Give an example meeting as a booking in the week that starts at `monday`.

    Functional: The times are local times of the example zone, stored in UTC.
    Technical: The organiser is first; the others keep the order of their answer lists.
    """
    zone = ZoneInfo(data.ZONE_NAME)
    day = monday + timedelta(days=example.day)

    def moment(local: time) -> datetime:
        """Give a local time of this day in UTC."""
        return datetime.combine(day, local, zone).astimezone(UTC)

    answers: dict[int, Answer] = {example.organiser_id: "accepted"}
    answers |= dict.fromkeys(example.accepted, "accepted")
    answers |= dict.fromkeys(example.waiting, "waiting")
    answers |= dict.fromkeys(example.declined, "declined")
    return Booking(
        title=example.title,
        note=example.note,
        organiser_id=example.organiser_id,
        room_id=example.room_id,
        starts_at=moment(example.start),
        ends_at=moment(example.end),
        invitations=tuple(Invitation(person_id=who, answer=a) for who, a in answers.items()),
    )


def _save_meeting(
    connection: sqlite3.Connection, example: data.ExampleMeeting, monday: date
) -> None:
    """Save an example meeting, as a repeat when it is in more than one week.

    Functional: A repeat is on the same weekday of each week.
    Technical: The times of each date come from the repeat, as after a change.
    """
    first = _booking_of(example, monday)
    if example.weeks == 1:
        store.insert_meeting(connection, first)
        return
    first_day = monday + timedelta(days=example.day)
    days = [first_day + timedelta(weeks=week) for week in range(example.weeks)]
    repeat = Repeat(
        days=(example.day,),
        start_time=f"{example.start:%H:%M}",
        minutes=(first.ends_at - first.starts_at) // timedelta(minutes=1),
        time_zone=data.ZONE_NAME,
        last_date=days[-1].isoformat(),
    )
    series = series_store.insert_series(connection, repeat)
    for day in days:
        starts_at, ends_at = times_on(day, series)
        update = {"starts_at": starts_at, "ends_at": ends_at, "series_id": series.id}
        store.insert_meeting(connection, first.model_copy(update=update))


# ==================== CORE ====================


# :::srv:::write:::
# only the first time
def save_example(connection: sqlite3.Connection, now: datetime, *, with_meetings: bool) -> None:
    """Add the team, and the example meetings if wanted, to a database without people.

    Functional: A database that has people stays as it is. The meetings are in the week of
    `now`, seen from the example zone.
    Technical: Runs in the write of the caller, so two starts at once cannot add it twice.
    """
    if team_store.list_people(connection):
        return
    for person in team.PEOPLE:
        team_store.insert_person(connection, person)
    for room in team.ROOMS:
        team_store.insert_room(connection, room)
    if not with_meetings:
        return
    today = now.astimezone(ZoneInfo(data.ZONE_NAME)).date()
    monday = today - timedelta(days=today.weekday())
    for example in data.MEETINGS:
        _save_meeting(connection, example, monday)
