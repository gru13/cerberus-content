"""Intent: Check a booking against the stored data."""

import sqlite3

from meetplan.meetings import rules, store
from meetplan.meetings.errors import RoomTakenError, RoomUnknownError
from meetplan.meetings.schemas import Booking
from meetplan.team import store as team_store
from meetplan.team.schemas import Room

# ==================== CORE ====================


# :::srv:::read:::
def known_room(connection: sqlite3.Connection, booking: Booking) -> Room | None:
    """Refuse unknown people or an unknown room, and give the room of the booking.

    Functional: An online booking gives None.
    Technical: Reads the team and the room in the transaction of the caller.
    Errors: PersonUnknownError, RoomUnknownError.
    """
    known_ids = {person.id for person in team_store.list_people(connection)}
    rules.check_people(booking.organiser_id, booking.invitations, known_ids)
    if booking.room_id is None:
        return None
    room = team_store.find_room(connection, booking.room_id)
    if room is None:
        raise RoomUnknownError(details={"room_id": "Choose a room of the list."})
    return room


# :::srv:::read:::
def check_booking(connection: sqlite3.Connection, booking: Booking, own_id: int | None) -> None:
    """Refuse a booking that breaks a rule that needs stored data.

    Functional: Checks known people and room first, then the time of the room, then seats.
    Technical: Runs inside the write of the caller, so the answer stays true until the save.
    Errors: PersonUnknownError, RoomUnknownError, RoomTakenError, RoomTooSmallError.
    """
    room = known_room(connection, booking)
    if room is None:
        return
    title = store.find_room_clash(connection, room.id, booking, own_id)
    if title is not None:
        reason = f'{room.name} is taken by "{title}" at this time.'
        raise RoomTakenError(details={"room_id": reason})
    rules.check_seats(room, booking.invitations)
