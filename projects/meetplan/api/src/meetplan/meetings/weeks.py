"""Intent: Give the meetings of one person in one local week."""

from pathlib import Path

from meetplan.database import reading
from meetplan.meetings import store
from meetplan.meetings.errors import PersonUnknownError
from meetplan.meetings.schemas import WeekView
from meetplan.team import store as team_store
from meetplan.times import week_range

# ==================== CORE ====================


# :::srv:::read:::
def get_week(database_path: Path, monday: str, zone_name: str, person_id: int) -> WeekView:
    """Give the meetings that invite this person and overlap the local week.

    Functional: Declined meetings are in it too. A meeting past Sunday midnight is in both
    weeks. Sorted by start, then id.
    Technical: Finds the week in UTC first, so a wrong input never reaches the database.
    Errors: DateInvalidError, TimeZoneUnknownError, PersonUnknownError, DatabaseFailedError.
    """
    start, end = week_range(monday, zone_name)
    with reading(database_path) as connection:
        if all(person.id != person_id for person in team_store.list_people(connection)):
            raise PersonUnknownError(details={"person": "Choose a person of the team."})
        meetings = store.list_overlapping(connection, start, end, person_id)
    return WeekView(monday=monday, time_zone=zone_name, meetings=meetings)
