"""Intent: Change or delete a meeting of a repeat with the later ones."""

import sqlite3
from datetime import date, timedelta
from pathlib import Path

from meetplan.database import writing
from meetplan.meetings import checks, rules, store
from meetplan.meetings.errors import MeetingChangedError
from meetplan.meetings.schemas import Booking, Meeting
from meetplan.series import store as series_store
from meetplan.series.checks import check_saved
from meetplan.series.dates import day_before, local_time_of, times_on
from meetplan.series.errors import SeriesDateMovedError, SeriesNotFoundError
from meetplan.series.schemas import Series, SeriesChangeInput, SeriesMeetingsView
from meetplan.team.schemas import Room

# ==================== HELPERS ====================


def _chosen(
    connection: sqlite3.Connection, series_id: int, meeting_id: int, version: int
) -> tuple[Series, Meeting, list[Meeting]]:
    """Give the repeat, the chosen meeting, and all meetings of the repeat.

    Functional: The meeting must be in the repeat and still have the seen version.
    Technical: Reads in the write of the caller.
    Errors: SeriesNotFoundError, MeetingChangedError.
    """
    series = series_store.find_series(connection, series_id)
    meetings = store.list_of_series(connection, series_id)
    chosen = next((meeting for meeting in meetings if meeting.id == meeting_id), None)
    if series is None or chosen is None:
        raise SeriesNotFoundError
    if chosen.version != version:
        raise MeetingChangedError
    return series, chosen, meetings


def _affected(chosen: Meeting, meetings: list[Meeting]) -> list[Meeting]:
    """Give the chosen meeting and the later ones that were not changed alone."""
    later = [meeting for meeting in meetings if meeting.starts_at > chosen.starts_at]
    return [chosen] + [meeting for meeting in later if not meeting.changed_alone]


def _ended_before(series: Series, day: date) -> Series:
    """Give a repeat that ends before a date, and never later than it did."""
    last_date = min(series.last_date, day_before(day).isoformat())
    return series.model_copy(update={"last_date": last_date})


def _series_from(
    connection: sqlite3.Connection,
    old: Series,
    chosen: Meeting,
    meetings: list[Meeting],
    data: SeriesChangeInput,
) -> Series:
    """Give the repeat that holds the chosen meeting and the later ones after a change.

    Functional: Without earlier meetings, the old repeat gets the new start and length.
    Else it ends the day before, and a new repeat takes the chosen and the later meetings.
    Technical: Also moves the later meetings that were changed alone, as they are.
    """
    start = local_time_of(data.starts_at, old.time_zone)
    chosen_day = start.date()
    new_values = {
        "start_time": f"{start:%H:%M}",
        "minutes": (data.ends_at - data.starts_at) // timedelta(minutes=1),
        # A meeting that was changed alone can be after the old last date.
        "last_date": max(old.last_date, chosen_day.isoformat()),
    }
    changed = old.model_copy(update=new_values)
    earlier = [
        meeting
        for meeting in meetings
        if meeting.starts_at <= chosen.starts_at and meeting.id != chosen.id
    ]
    if not earlier:
        series_store.update_series(connection, changed)
        return changed
    series_store.update_series(connection, _ended_before(old, chosen_day))
    split = series_store.insert_series(connection, changed)
    for meeting in meetings:
        if meeting.starts_at > chosen.starts_at:
            store.move_to_series(connection, meeting.id, split.id)
    return split


def _new_booking(meeting: Meeting, data: SeriesChangeInput, series: Series, day: date) -> Booking:
    """Give a meeting of the repeat as it is after the change.

    Functional: The chosen meeting gets the sent times; another one keeps its date `day`.
    A new time makes everyone but the organiser wait again. Nothing is changed alone.
    Technical: The same rule for the answers as for one meeting.
    """
    times = (data.starts_at, data.ends_at)
    if meeting.id != data.meeting_id:
        times = times_on(day, series)
    time_changed = (meeting.starts_at, meeting.ends_at) != times
    return Booking(
        title=data.title,
        note=data.note,
        organiser_id=meeting.organiser_id,
        room_id=data.room_id,
        starts_at=times[0],
        ends_at=times[1],
        invitations=rules.invitations_for(
            meeting.organiser_id, data.person_ids, meeting.invitations, time_changed=time_changed
        ),
        series_id=series.id,
    )


def _save_change(
    connection: sqlite3.Connection,
    meetings: list[Meeting],
    data: SeriesChangeInput,
    series: Series,
) -> tuple[list[Meeting], Room | None]:
    """Save the new form of each affected meeting.

    Functional: Gives the saved meetings, and the room that they use.
    Technical: Refuses unknown people or room before the first save.
    Errors: PersonUnknownError, RoomUnknownError, SeriesDatesInvalidError.
    """
    room = None
    for meeting in meetings:
        day = local_time_of(meeting.starts_at, series.time_zone).date()
        booking = _new_booking(meeting, data, series, day)
        room = checks.known_room(connection, booking)
        store.update_meeting(connection, meeting.id, booking)
    ids = {meeting.id for meeting in meetings}
    saved = [item for item in store.list_of_series(connection, series.id) if item.id in ids]
    return saved, room


# ==================== CORE ====================


# :::srv:::write:::
# all or nothing
def change_series(
    database_path: Path, series_id: int, data: SeriesChangeInput
) -> SeriesMeetingsView:
    """Change a meeting of a repeat and the later ones that were not changed alone.

    Functional: The chosen one is always changed. Its date stays.
    Technical: One write: find, split if needed, save all rows, then check them.
    Errors: MeetingLengthInvalidError, SeriesNotFoundError, MeetingChangedError,
    SeriesDateMovedError, PersonUnknownError, RoomUnknownError, SeriesRoomTakenError,
    RoomTooSmallError, DatabaseFailedError.
    """
    rules.check_length(data.starts_at, data.ends_at)
    with writing(database_path) as connection:
        old, chosen, meetings = _chosen(connection, series_id, data.meeting_id, data.version)
        old_day = local_time_of(chosen.starts_at, old.time_zone).date()
        if local_time_of(data.starts_at, old.time_zone).date() != old_day:
            reason = "Keep the date. Only this meeting can move to another day."
            raise SeriesDateMovedError(details={"starts_at": reason})
        series = _series_from(connection, old, chosen, meetings, data)
        saved, room = _save_change(connection, _affected(chosen, meetings), data, series)
        check_saved(connection, room, saved, series.time_zone)
        return SeriesMeetingsView(**series.model_dump(), meetings=saved)


# :::srv:::write:::
def delete_series(database_path: Path, series_id: int, meeting_id: int, version: int) -> None:
    """Delete a meeting of a repeat and the later ones that were not changed alone.

    Functional: The repeat then ends the day before. Without meetings it is deleted too.
    Technical: One write.
    Errors: SeriesNotFoundError, MeetingChangedError, DatabaseFailedError.
    """
    with writing(database_path) as connection:
        series, chosen, meetings = _chosen(connection, series_id, meeting_id, version)
        for meeting in _affected(chosen, meetings):
            store.delete_meeting(connection, meeting.id)
        chosen_day = local_time_of(chosen.starts_at, series.time_zone).date()
        series_store.update_series(connection, _ended_before(series, chosen_day))
        series_store.delete_if_empty(connection, series_id)
