"""Intent: Store the meetings in the database."""

import sqlite3
from datetime import datetime

from meetplan.meetings.schemas import Answer, Booking, Invitation, Meeting
from meetplan.times import from_text, to_text

# A meeting overlaps a time when it starts before the end of that time and ends after its
# start. Touching is not overlapping. The two values are the end, then the start.
OVERLAPS = "starts_at < ? AND ends_at > ?"

# ==================== HELPERS ====================


def _values_of(booking: Booking) -> tuple[str | int | None, ...]:
    """Give the column values of a booking, in the order of the table.

    Functional: The times become UTC text.
    Technical: The insert and the update use the same order.
    """
    return (
        booking.title,
        booking.note,
        booking.organiser_id,
        booking.room_id,
        to_text(booking.starts_at),
        to_text(booking.ends_at),
        booking.series_id,
        booking.changed_alone,
    )


def _insert_invitations(
    connection: sqlite3.Connection, meeting_id: int, invitations: tuple[Invitation, ...]
) -> None:
    """Add the invitations of a meeting.

    Functional: One row for each person.
    Technical: One `executemany` in the write of the caller.
    """
    connection.executemany(
        "INSERT INTO invitations (meeting_id, person_id, answer) VALUES (?, ?, ?)",
        [(meeting_id, item.person_id, item.answer) for item in invitations],
    )


# ==================== CORE ====================


# :::srv:::read:::
def meeting_of(connection: sqlite3.Connection, row: sqlite3.Row) -> Meeting:
    """Build a Meeting from its row and its invitations.

    Functional: The organiser is first, then the other people in the order of their ids.
    Technical: One more query for the invitations of this meeting.
    """
    invitation_rows = connection.execute(
        "SELECT person_id, answer FROM invitations WHERE meeting_id = ? "
        "ORDER BY person_id != ?, person_id",
        (row["id"], row["organiser_id"]),
    )
    values = dict(row)
    values["starts_at"] = from_text(row["starts_at"])
    values["ends_at"] = from_text(row["ends_at"])
    return Meeting(**values, invitations=tuple(Invitation(**dict(i)) for i in invitation_rows))


# :::srv:::read:::
def find_meeting(connection: sqlite3.Connection, meeting_id: int) -> Meeting | None:
    """Give one meeting, if there is one with this id."""
    row = connection.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,)).fetchone()
    return None if row is None else meeting_of(connection, row)


# :::srv:::read:::
def list_overlapping(
    connection: sqlite3.Connection, start: datetime, end: datetime, person_id: int | None = None
) -> list[Meeting]:
    """Give the meetings that overlap the time from `start` to `end`.

    Functional: Sorted by start, then id. With a person, only the meetings that invite this
    person, with any answer.
    Technical: The stored text has the time order, so SQL compares the text.
    """
    query = f"SELECT * FROM meetings WHERE {OVERLAPS}"  # noqa: S608 (fixed text only)
    values: list[str | int] = [to_text(end), to_text(start)]
    if person_id is not None:
        query += " AND id IN (SELECT meeting_id FROM invitations WHERE person_id = ?)"
        values.append(person_id)
    rows = connection.execute(query + " ORDER BY starts_at, id", values).fetchall()
    return [meeting_of(connection, row) for row in rows]


# :::srv:::read:::
def list_of_series(connection: sqlite3.Connection, series_id: int) -> list[Meeting]:
    """Give the meetings of a repeat, sorted by start, then id."""
    query = "SELECT * FROM meetings WHERE series_id = ? ORDER BY starts_at, id"
    rows = connection.execute(query, (series_id,)).fetchall()
    return [meeting_of(connection, row) for row in rows]


# :::srv:::read:::
def find_room_clash(
    connection: sqlite3.Connection, room_id: int, booking: Booking, own_id: int | None
) -> str | None:
    """Give the title of another meeting that has this room during the booking.

    Functional: The meeting `own_id` itself never counts. No clash gives None.
    Technical: The first of the overlapping meetings by start. `IS NOT` also works with None.
    """
    query = (
        "SELECT title FROM meetings WHERE room_id = ? AND id IS NOT ? "  # noqa: S608
        f"AND {OVERLAPS} ORDER BY starts_at, id"
    )
    values = (room_id, own_id, to_text(booking.ends_at), to_text(booking.starts_at))
    row = connection.execute(query, values).fetchone()
    return None if row is None else row["title"]


# :::srv:::write:::
def insert_meeting(connection: sqlite3.Connection, booking: Booking) -> int:
    """Add a meeting with version 1 and its invitations, and give its id.

    Functional: The caller checks the rules before.
    Technical: `RETURNING` gives the id of the new row.
    """
    row = connection.execute(
        "INSERT INTO meetings (title, note, organiser_id, room_id, starts_at, ends_at, "
        "series_id, changed_alone, version) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1) RETURNING id",
        _values_of(booking),
    ).fetchone()
    _insert_invitations(connection, row["id"], booking.invitations)
    return row["id"]


# :::srv:::write:::
def update_meeting(connection: sqlite3.Connection, meeting_id: int, booking: Booking) -> None:
    """Replace a meeting and its invitations, and add 1 to its version.

    Functional: The caller checks the rules and the version before.
    Technical: Deletes the old invitations and adds the new ones in the write of the caller.
    """
    connection.execute(
        "UPDATE meetings SET title = ?, note = ?, organiser_id = ?, room_id = ?, "
        "starts_at = ?, ends_at = ?, series_id = ?, changed_alone = ?, version = version + 1 "
        "WHERE id = ?",
        (*_values_of(booking), meeting_id),
    )
    connection.execute("DELETE FROM invitations WHERE meeting_id = ?", (meeting_id,))
    _insert_invitations(connection, meeting_id, booking.invitations)


# :::srv:::write:::
def delete_meeting(connection: sqlite3.Connection, meeting_id: int) -> None:
    """Delete a meeting. The database deletes its invitations with it."""
    connection.execute("DELETE FROM meetings WHERE id = ?", (meeting_id,))


# :::srv:::write:::
def update_answer(
    connection: sqlite3.Connection, meeting_id: int, person_id: int, answer: Answer
) -> None:
    """Store the answer of an invited person.

    Functional: The version of the meeting stays.
    Technical: One update in the write of the caller.
    """
    connection.execute(
        "UPDATE invitations SET answer = ? WHERE meeting_id = ? AND person_id = ?",
        (answer, meeting_id, person_id),
    )


# :::srv:::write:::
def move_to_series(connection: sqlite3.Connection, meeting_id: int, series_id: int) -> None:
    """Move a meeting to another repeat. Nothing else changes, also not the version."""
    connection.execute("UPDATE meetings SET series_id = ? WHERE id = ?", (series_id, meeting_id))
