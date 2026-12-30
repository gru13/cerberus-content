"""Intent: Do the steps of a search for meetings."""

import sqlite3
from itertools import islice
from pathlib import Path

from meetplan.clock import Clock
from meetplan.database import reading
from meetplan.meetings.errors import PersonUnknownError, RoomUnknownError
from meetplan.meetings.store import meeting_of
from meetplan.search import store
from meetplan.search.schemas import SearchInput, SearchView
from meetplan.team import store as team_store

RESULT_COUNT_MAX = 50

# ==================== HELPERS ====================


def _check_filters(connection: sqlite3.Connection, data: SearchInput) -> None:
    """Refuse a person or a room that does not exist.

    Functional: `details` names the parameter of the address.
    Technical: The room is compared as text, so other text is unknown too.
    Errors: PersonUnknownError, RoomUnknownError.
    """
    people = {person.id for person in team_store.list_people(connection)}
    if data.person_id is not None and data.person_id not in people:
        raise PersonUnknownError(details={"person": "Choose a person of the team."})
    rooms = {str(room.id) for room in team_store.list_rooms(connection)}
    if data.room is not None and data.room not in rooms | {"online"}:
        raise RoomUnknownError(details={"room": "Choose a room of the list."})


def _has_words(row: sqlite3.Row, words: list[str]) -> bool:
    """Tell if every word is in the title or the note, in any case of the letters."""
    title, note = row["title"].casefold(), row["note"].casefold()
    return all(word in title or word in note for word in words)


# ==================== CORE ====================


# :::srv:::read:::
def search(database_path: Path, clock: Clock, data: SearchInput) -> SearchView:
    """Find meetings by words, person, room, and time.

    Functional: At most 50 meetings; `more` tells that there are others.
    Technical: SQL filters and sorts; the words are checked here, because SQLite cannot
    ignore the case of letters such as "Ä".
    Limits: Reads until one meeting more than RESULT_COUNT_MAX fits.
    Errors: PersonUnknownError, RoomUnknownError, DatabaseFailedError.
    """
    words = data.text.casefold().split()
    with reading(database_path) as connection:
        _check_filters(connection, data)
        rows = store.rows_for(connection, data, clock.now())
        fitting = (row for row in rows if _has_words(row, words))
        found = list(islice(fitting, RESULT_COUNT_MAX + 1))
        meetings = [meeting_of(connection, row) for row in found[:RESULT_COUNT_MAX]]
    return SearchView(meetings=meetings, more=len(found) > RESULT_COUNT_MAX)
