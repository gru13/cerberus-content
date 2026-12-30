"""Intent: Describe the data of the search for a free time."""

from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from meetplan.meetings.fields import PersonIds

MINUTES_MIN = 15
MINUTES_MAX = 720
MODEL_CONFIG = ConfigDict(extra="forbid", frozen=True)

# ==================== DATA ====================


# :::sch:::
class Interval(BaseModel):
    """A time from its start up to, but not at, its end."""

    model_config = MODEL_CONFIG

    starts_at: datetime
    ends_at: datetime

    def contains(self, other: Interval) -> bool:
        """Tell if the other time is completely inside this one."""
        return self.starts_at <= other.starts_at and other.ends_at <= self.ends_at

    def overlaps(self, other: Interval) -> bool:
        """Tell if both times share a moment. Touching is not overlapping."""
        return self.starts_at < other.ends_at and self.ends_at > other.starts_at


# :::sch:::
class SearchedDays(BaseModel):
    """The days of a search: the first local day, their number, and their time in UTC."""

    model_config = MODEL_CONFIG

    first_day: date
    day_count: int
    window: Interval


# :::sch:::in:::
class FreeTimesInput(BaseModel):
    """What a person gives to search for a free time."""

    model_config = MODEL_CONFIG

    person_ids: Annotated[PersonIds, Field(min_length=1)]
    minutes: Annotated[int, Field(ge=MINUTES_MIN, le=MINUTES_MAX, multiple_of=15)]
    from_date: str
    to_date: str
    time_zone: str


# :::sch:::out:::
class BusyTime(Interval):
    """A meeting that keeps a person busy."""

    title: str


# :::sch:::out:::
class PersonTimes(BaseModel):
    """When one person works and when this person is busy."""

    model_config = MODEL_CONFIG

    person_id: int
    working: list[Interval]
    busy: list[BusyTime]


# :::sch:::out:::
class Suggestion(Interval):
    """A time at which everyone is free, with a room for it."""

    room_id: int


# :::sch:::out:::
class FreeTimesView(BaseModel):
    """The suggestions, and the times of each person to show them."""

    model_config = MODEL_CONFIG

    suggestions: list[Suggestion]
    people: list[PersonTimes]
