"""Intent: Do the steps of a search for a free time."""

from datetime import timedelta
from pathlib import Path

from meetplan.clock import Clock
from meetplan.database import reading
from meetplan.free_times.days import searched_days
from meetplan.free_times.person_times import person_times
from meetplan.free_times.schemas import FreeTimesInput, FreeTimesView
from meetplan.free_times.search import suggestions
from meetplan.meetings import store
from meetplan.meetings.errors import PersonUnknownError
from meetplan.team import store as team_store
from meetplan.team.schemas import Person

# ==================== HELPERS ====================


def _chosen(people: list[Person], person_ids: tuple[int, ...]) -> list[Person]:
    """Give the people with these ids, in the order of the ids.

    Functional: Every id must be known.
    Technical: Looks each id up in the team.
    Errors: PersonUnknownError.
    """
    by_id = {person.id: person for person in people}
    if any(person_id not in by_id for person_id in person_ids):
        raise PersonUnknownError(details={"person_ids": "Choose people of the team."})
    return [by_id[person_id] for person_id in person_ids]


# ==================== CORE ====================


# :::srv:::read:::
def find_free_times(database_path: Path, clock: Clock, data: FreeTimesInput) -> FreeTimesView:
    """Suggest times for a meeting of some people, and show their times.

    Functional: Changes nothing.
    Technical: Reads the team and the meetings in one transaction, then calculates.
    Errors: DatesInvalidError, TimeZoneUnknownError, PersonUnknownError, DatabaseFailedError.
    """
    days = searched_days(data)
    with reading(database_path) as connection:
        people = _chosen(team_store.list_people(connection), data.person_ids)
        rooms = team_store.list_rooms(connection)
        meetings = store.list_overlapping(connection, days.window.starts_at, days.window.ends_at)
    times = [person_times(person, days, meetings) for person in people]
    length = timedelta(minutes=data.minutes)
    found = suggestions(days.window, clock.now(), length, times, rooms, meetings)
    return FreeTimesView(suggestions=found, people=times)
