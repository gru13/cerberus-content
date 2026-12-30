"""Intent: Open the SQLite database for one read or one write."""

import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from meetplan.errors import DatabaseFailedError

# How long a call waits when another call holds the database.
BUSY_TIMEOUT_SECONDS = 5

# Times are text such as "2026-12-01T09:00:00Z", so the text order is the time order.
# Why: AUTOINCREMENT never gives the id of a deleted meeting again, so an old page that still
# holds that id cannot change or delete a newer meeting.
TABLE_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS people (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        time_zone TEXT NOT NULL,
        work_start TEXT NOT NULL,
        work_end TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS rooms (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        seats INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS series (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        days TEXT NOT NULL,
        start_time TEXT NOT NULL,
        minutes INTEGER NOT NULL,
        time_zone TEXT NOT NULL,
        last_date TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS meetings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        note TEXT NOT NULL,
        organiser_id INTEGER NOT NULL REFERENCES people(id),
        room_id INTEGER NULL REFERENCES rooms(id),
        starts_at TEXT NOT NULL,
        ends_at TEXT NOT NULL,
        version INTEGER NOT NULL,
        series_id INTEGER NULL REFERENCES series(id),
        changed_alone INTEGER NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS invitations (
        meeting_id INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
        person_id INTEGER NOT NULL REFERENCES people(id),
        answer TEXT NOT NULL CHECK (answer IN ('accepted', 'declined', 'waiting')),
        PRIMARY KEY (meeting_id, person_id)
    )
    """,
    # Why: the end is the useful limit, because most stored meetings are over.
    "CREATE INDEX IF NOT EXISTS meetings_ends_at ON meetings(ends_at)",
    "CREATE INDEX IF NOT EXISTS meetings_room_ends_at ON meetings(room_id, ends_at)",
    "CREATE INDEX IF NOT EXISTS meetings_series_id ON meetings(series_id)",
    "CREATE INDEX IF NOT EXISTS invitations_person_id ON invitations(person_id)",
)


# ==================== HELPERS ====================


# always closed again
@contextmanager
def _connect(path: Path) -> Generator[sqlite3.Connection]:
    """Give one new connection, and close it at the end.

    Functional: A database problem comes out as one error of our own. Other errors pass through.
    Technical: No automatic transactions. Closing also rolls back a transaction that is open.
    Limits: Waits at most BUSY_TIMEOUT_SECONDS for a locked database.
    Errors: DatabaseFailedError (SQLite or the file system fails).
    """
    try:
        connection = sqlite3.connect(path, timeout=BUSY_TIMEOUT_SECONDS, isolation_level=None)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            yield connection
        finally:
            connection.close()
    except (sqlite3.Error, OSError) as error:
        raise DatabaseFailedError from error


# ==================== CORE ====================


# :::inf:::
# one unchanging picture
@contextmanager
def reading(path: Path) -> Generator[sqlite3.Connection]:
    """Give a connection for reading.

    Functional: All queries in one block see the same data, also when a write happens.
    Technical: One transaction around the queries. Closing the connection ends it.
    Errors: DatabaseFailedError.
    """
    with _connect(path) as connection:
        connection.execute("BEGIN")
        yield connection


# :::inf:::
# all or nothing
@contextmanager
def writing(path: Path) -> Generator[sqlite3.Connection]:
    """Give a connection for one change.

    Functional: Saves all of the change at the end. Any error saves nothing.
    Technical: `BEGIN IMMEDIATE` lets one writer in at a time, so a check in the block stays
    true until the commit. After an error there is no commit, and closing rolls back.
    Errors: DatabaseFailedError.
    """
    with _connect(path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        yield connection
        connection.commit()


# :::inf:::
def make_folder(path: Path) -> None:
    """Make the folder of the database file when it is missing.

    Functional: A folder that is there stays as it is.
    Technical: Also makes the folders above it.
    Errors: DatabaseFailedError.
    """
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise DatabaseFailedError from error


# :::inf:::
def create_tables(connection: sqlite3.Connection) -> None:
    """Make the tables and indexes that are missing.

    Functional: Data that is there stays.
    Technical: Runs each statement of TABLE_STATEMENTS in the write of the caller.
    """
    for statement in TABLE_STATEMENTS:
        connection.execute(statement)
