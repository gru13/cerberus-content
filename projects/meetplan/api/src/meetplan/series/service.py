"""Intent: Do the steps for a repeating meeting."""

import sqlite3
from datetime import date
from pathlib import Path

from meetplan.database import reading, writing
from meetplan.meetings import checks, rules, store
from meetplan.meetings.schemas import Booking, Meeting
from meetplan.series import store as series_store
from meetplan.series.checks import check_saved
from meetplan.series.dates import local_time_of, repeat_dates, repeat_of, times_on
from meetplan.series.errors import SeriesNotFoundError
from meetplan.series.schemas import Series, SeriesInput, SeriesMeetingsView
from meetplan.team import store as team_store

# ==================== HELPERS ====================


def _first_booking(data: SeriesInput) -> Booking:
    """Give the meeting of the first date, not yet part of a repeat.

    Functional: The organiser is invited and accepted, everyone else waits.
    Technical: Takes the fields that a single meeting has too.
    """
    return Booking(
        **data.model_dump(exclude={"person_ids", "days", "last_date"}),
        invitations=rules.invitations_for(data.organiser_id, data.person_ids),
    )


def _insert_dates(
    connection: sqlite3.Connection, first: Booking, first_day: date, series: Series
) -> list[Meeting]:
    """Save one meeting for each date of a repeat.

    Functional: The first date keeps the times of the input.
    Technical: Each other date gets its own UTC times from the local start.
    """
    for day in repeat_dates(first_day, series):
        booking = first.model_copy(update={"series_id": series.id})
        if day != first_day:
            starts_at, ends_at = times_on(day, series)
            booking = booking.model_copy(update={"starts_at": starts_at, "ends_at": ends_at})
        store.insert_meeting(connection, booking)
    return store.list_of_series(connection, series.id)


# ==================== CORE ====================


# :::srv:::write:::
# all or nothing
def create_series(database_path: Path, data: SeriesInput) -> SeriesMeetingsView:
    """Save a repeating meeting with one meeting for each of its dates.

    Functional: Refused as a whole when one date cannot be saved.
    Technical: One write: check the input, save all rows, then check the rows.
    Errors: MeetingLengthInvalidError, PersonUnknownError, RoomUnknownError,
    SeriesDatesInvalidError, SeriesRoomTakenError, RoomTooSmallError, DatabaseFailedError.
    """
    rules.check_length(data.starts_at, data.ends_at)
    first = _first_booking(data)
    with writing(database_path) as connection:
        room = checks.known_room(connection, first)
        people = team_store.list_people(connection)
        zone = next(person.time_zone for person in people if person.id == data.organiser_id)
        series = series_store.insert_series(connection, repeat_of(data, zone))
        first_day = local_time_of(data.starts_at, zone).date()
        meetings = _insert_dates(connection, first, first_day, series)
        check_saved(connection, room, meetings, zone)
        return SeriesMeetingsView(**series.model_dump(), meetings=meetings)


# :::srv:::read:::
def get_series(database_path: Path, series_id: int) -> Series:
    """Give one repeat, without its meetings.

    Functional: Changes nothing.
    Technical: One read.
    Errors: SeriesNotFoundError, DatabaseFailedError.
    """
    with reading(database_path) as connection:
        series = series_store.find_series(connection, series_id)
    if series is None:
        raise SeriesNotFoundError
    return series
