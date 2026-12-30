"""Intent: Read the meetings that a search can find."""

import sqlite3
from datetime import datetime

from meetplan.search.schemas import SearchInput
from meetplan.times import to_text

# ==================== CORE ====================


# :::srv:::read:::
def rows_for(connection: sqlite3.Connection, data: SearchInput, now: datetime) -> sqlite3.Cursor:
    """Give the meeting rows that fit the time, the person, and the room of a search.

    Functional: Upcoming meetings end after `now`, earliest first. Past meetings ended by
    `now`, latest first. The words of the text are not checked here.
    Technical: Joins fixed conditions; all values go in as parameters.
    """
    past = data.when == "past"
    conditions = ["ends_at <= ?" if past else "ends_at > ?"]
    values: list[str | int] = [to_text(now)]
    if data.person_id is not None:
        conditions.append("id IN (SELECT meeting_id FROM invitations WHERE person_id = ?)")
        values.append(data.person_id)
    if data.room == "online":
        conditions.append("room_id IS NULL")
    elif data.room is not None:
        conditions.append("room_id = ?")
        values.append(int(data.room))
    order = "starts_at DESC, id DESC" if past else "starts_at, id"
    where = " AND ".join(conditions)
    query = f"SELECT * FROM meetings WHERE {where} ORDER BY {order}"  # noqa: S608 (fixed text)
    return connection.execute(query, values)
