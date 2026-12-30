"""Intent: Store the repeats in the database."""

import sqlite3

from meetplan.series.schemas import Repeat, Series

# ==================== HELPERS ====================


def _values_of(repeat: Repeat) -> tuple[str, str, int, str, str]:
    """Give the column values of a repeat, in the order of the table.

    Functional: The days become text such as "0,2,4".
    Technical: The insert and the update use the same order.
    """
    days = ",".join(str(day) for day in repeat.days)
    return days, repeat.start_time, repeat.minutes, repeat.time_zone, repeat.last_date


# ==================== CORE ====================


# :::srv:::read:::
def find_series(connection: sqlite3.Connection, series_id: int) -> Series | None:
    """Give one repeat, if there is one with this id.

    Functional: The days are numbers again.
    Technical: Splits the stored text at the commas.
    """
    row = connection.execute("SELECT * FROM series WHERE id = ?", (series_id,)).fetchone()
    if row is None:
        return None
    values = dict(row)
    values["days"] = tuple(int(day) for day in row["days"].split(","))
    return Series(**values)


# :::srv:::write:::
def insert_series(connection: sqlite3.Connection, repeat: Repeat) -> Series:
    """Add a repeat and give it with its id.

    Functional: The meetings are added by the caller.
    Technical: `RETURNING` gives the id of the new row.
    """
    row = connection.execute(
        "INSERT INTO series (days, start_time, minutes, time_zone, last_date) "
        "VALUES (?, ?, ?, ?, ?) RETURNING id",
        _values_of(repeat),
    ).fetchone()
    return Series(**repeat.model_dump(exclude={"id"}), id=row["id"])


# :::srv:::write:::
def update_series(connection: sqlite3.Connection, series: Series) -> None:
    """Replace the stored values of a repeat.

    Functional: Its meetings do not change.
    Technical: One update in the write of the caller.
    """
    connection.execute(
        "UPDATE series SET days = ?, start_time = ?, minutes = ?, time_zone = ?, "
        "last_date = ? WHERE id = ?",
        (*_values_of(series), series.id),
    )


# :::srv:::write:::
def delete_if_empty(connection: sqlite3.Connection, series_id: int) -> None:
    """Delete a repeat that has no meeting left.

    Functional: A repeat with a meeting stays.
    Technical: One delete with a check for meetings.
    """
    connection.execute(
        "DELETE FROM series WHERE id = ? "
        "AND NOT EXISTS (SELECT 1 FROM meetings WHERE series_id = ?)",
        (series_id, series_id),
    )
