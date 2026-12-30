"""Intent: Check the saved meetings of a repeat."""

import sqlite3

from meetplan.meetings import rules, store
from meetplan.meetings.schemas import Meeting
from meetplan.series.dates import local_time_of
from meetplan.series.errors import SeriesRoomTakenError
from meetplan.team.schemas import Room

# ==================== CORE ====================


# :::srv:::read:::
# all taken dates
def check_saved(
    connection: sqlite3.Connection, room: Room | None, meetings: list[Meeting], time_zone: str
) -> None:
    """Refuse saved meetings whose room is taken or too small.

    Functional: Names every taken date, as local dates of the zone, in order.
    Technical: Runs after all rows are saved, so it also finds clashes among them. The
    error undoes the write of the caller.
    Errors: SeriesRoomTakenError, RoomTooSmallError.
    """
    if room is None:
        return
    taken = sorted(
        {
            local_time_of(meeting.starts_at, time_zone).date().isoformat()
            for meeting in meetings
            if store.find_room_clash(connection, room.id, meeting, meeting.id) is not None
        }
    )
    if taken:
        word = "date" if len(taken) == 1 else "dates"
        reason = f"{room.name} is taken on {len(taken)} {word}."
        raise SeriesRoomTakenError(details={"room_id": reason, "dates": ", ".join(taken)})
    for meeting in meetings:
        rules.check_seats(room, meeting.invitations)
