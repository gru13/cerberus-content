"""Intent: Do the steps of each meeting action."""

import sqlite3
from datetime import datetime
from pathlib import Path

from meetplan.database import reading, writing
from meetplan.meetings import checks, rules, store
from meetplan.meetings.errors import (
    AnswerNotInvitedError,
    AnswerOrganiserError,
    MeetingChangedError,
    MeetingNotFoundError,
)
from meetplan.meetings.schemas import (
    AnswerInput,
    Booking,
    ChangeInput,
    CreateInput,
    Invitation,
    Meeting,
    MeetingsView,
)
from meetplan.series import store as series_store
from meetplan.team import store as team_store

# ==================== HELPERS ====================


def _existing(connection: sqlite3.Connection, meeting_id: int) -> Meeting:
    """Give the meeting with this id, or refuse the call.

    Functional: Never gives None.
    Technical: Reads in the transaction of the caller.
    Errors: MeetingNotFoundError.
    """
    meeting = store.find_meeting(connection, meeting_id)
    if meeting is None:
        raise MeetingNotFoundError
    return meeting


# ==================== CORE ====================


# :::srv:::read:::
def list_between(database_path: Path, starts_at: datetime, ends_at: datetime) -> MeetingsView:
    """Give every meeting of the team that overlaps this time.

    Functional: Touching is not overlapping. The time is at most 7 days long.
    Technical: Checks the range first, so a wrong input never reaches the database.
    Errors: RangeInvalidError, DatabaseFailedError.
    """
    rules.check_range(starts_at, ends_at)
    with reading(database_path) as connection:
        return MeetingsView(meetings=store.list_overlapping(connection, starts_at, ends_at))


# :::srv:::read:::
def get_meeting(database_path: Path, meeting_id: int) -> Meeting:
    """Give one meeting.

    Functional: Changes nothing.
    Technical: One read of the meeting and its invitations.
    Errors: MeetingNotFoundError, DatabaseFailedError.
    """
    with reading(database_path) as connection:
        return _existing(connection, meeting_id)


# :::srv:::write:::
# one room, once
def create(database_path: Path, data: CreateInput) -> Meeting:
    """Save a new meeting.

    Functional: Refused when a rule does not hold, also for calls at the same time.
    Technical: Checks and inserts in one write, so no other booking can come between.
    Errors: MeetingLengthInvalidError, PersonUnknownError, RoomUnknownError, RoomTakenError,
    RoomTooSmallError, DatabaseFailedError.
    """
    rules.check_length(data.starts_at, data.ends_at)
    booking = Booking(
        **data.model_dump(exclude={"person_ids"}),
        invitations=rules.invitations_for(data.organiser_id, data.person_ids),
    )
    with writing(database_path) as connection:
        checks.check_booking(connection, booking, None)
        meeting_id = store.insert_meeting(connection, booking)
        return _existing(connection, meeting_id)


# :::srv:::write:::
# never over newer data
def change(database_path: Path, meeting_id: int, data: ChangeInput) -> Meeting:
    """Replace a meeting that still has the version that the person saw.

    Functional: A new start or end makes everyone but the organiser wait again. A date of a
    repeat is then marked as changed alone.
    Technical: One write: find, compare the version, check the rules, save.
    Errors: MeetingLengthInvalidError, MeetingNotFoundError, MeetingChangedError,
    PersonUnknownError, RoomUnknownError, RoomTakenError, RoomTooSmallError,
    DatabaseFailedError.
    """
    rules.check_length(data.starts_at, data.ends_at)
    with writing(database_path) as connection:
        old = _existing(connection, meeting_id)
        if old.version != data.version:
            raise MeetingChangedError
        time_changed = (old.starts_at, old.ends_at) != (data.starts_at, data.ends_at)
        invitations = rules.invitations_for(
            old.organiser_id, data.person_ids, old.invitations, time_changed=time_changed
        )
        booking = Booking(
            **data.model_dump(exclude={"person_ids", "version"}),
            organiser_id=old.organiser_id,
            invitations=invitations,
            series_id=old.series_id,
            changed_alone=old.series_id is not None,
        )
        checks.check_booking(connection, booking, meeting_id)
        store.update_meeting(connection, meeting_id, booking)
        return _existing(connection, meeting_id)


# :::srv:::write:::
# the last seat, once
def answer(database_path: Path, meeting_id: int, data: AnswerInput) -> Meeting:
    """Save the answer of an invited person.

    Functional: The version stays. An accept needs a free seat; a decline never does.
    Technical: Checks and saves in one write, so two accepts cannot take the same seat.
    Errors: MeetingNotFoundError, MeetingChangedError, AnswerNotInvitedError,
    AnswerOrganiserError, RoomTooSmallError, DatabaseFailedError.
    """
    with writing(database_path) as connection:
        meeting = _existing(connection, meeting_id)
        if meeting.version != data.version:
            raise MeetingChangedError
        if all(item.person_id != data.person_id for item in meeting.invitations):
            raise AnswerNotInvitedError(details={"person_id": "This person is not invited."})
        if data.person_id == meeting.organiser_id:
            raise AnswerOrganiserError
        if data.answer == "accepted" and meeting.room_id is not None:
            room = team_store.find_room(connection, meeting.room_id)
            after = [item for item in meeting.invitations if item.person_id != data.person_id]
            after.append(Invitation(person_id=data.person_id, answer=data.answer))
            if room is not None:
                rules.check_seats(room, after)
        store.update_answer(connection, meeting_id, data.person_id, data.answer)
        return _existing(connection, meeting_id)


# :::srv:::write:::
def delete(database_path: Path, meeting_id: int, version: int) -> None:
    """Delete a meeting that still has the version that the person saw.

    Functional: Its invitations go with it, and also a repeat that has no date left.
    Technical: One write: find, compare the version, delete.
    Errors: MeetingNotFoundError, MeetingChangedError, DatabaseFailedError.
    """
    with writing(database_path) as connection:
        meeting = _existing(connection, meeting_id)
        if meeting.version != version:
            raise MeetingChangedError
        store.delete_meeting(connection, meeting_id)
        if meeting.series_id is not None:
            series_store.delete_if_empty(connection, meeting.series_id)
