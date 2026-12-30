"""Intent: Store the team in the database."""

import sqlite3

from meetplan.team.schemas import Person, Room

# ==================== CORE ====================


# :::srv:::read:::
def list_people(connection: sqlite3.Connection) -> list[Person]:
    """Give all people in the order of their ids."""
    rows = connection.execute("SELECT * FROM people ORDER BY id")
    return [Person(**dict(row)) for row in rows]


# :::srv:::read:::
def list_rooms(connection: sqlite3.Connection) -> list[Room]:
    """Give all rooms in the order of their ids."""
    rows = connection.execute("SELECT * FROM rooms ORDER BY id")
    return [Room(**dict(row)) for row in rows]


# :::srv:::read:::
def find_room(connection: sqlite3.Connection, room_id: int) -> Room | None:
    """Give one room, if there is one with this id."""
    row = connection.execute("SELECT * FROM rooms WHERE id = ?", (room_id,)).fetchone()
    return None if row is None else Room(**dict(row))


# :::srv:::write:::
def insert_person(connection: sqlite3.Connection, person: Person) -> None:
    """Add a person with the given id.

    Functional: The person keeps this id.
    Technical: One insert in the write of the caller.
    """
    connection.execute(
        "INSERT INTO people (id, name, time_zone, work_start, work_end) VALUES (?, ?, ?, ?, ?)",
        (person.id, person.name, person.time_zone, person.work_start, person.work_end),
    )


# :::srv:::write:::
def insert_room(connection: sqlite3.Connection, room: Room) -> None:
    """Add a room with the given id."""
    connection.execute(
        "INSERT INTO rooms (id, name, seats) VALUES (?, ?, ?)", (room.id, room.name, room.seats)
    )
