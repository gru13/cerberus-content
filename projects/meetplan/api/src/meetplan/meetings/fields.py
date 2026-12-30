"""Intent: Define the kinds of value that a request can hold."""

from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, AwareDatetime, Field, StringConstraints
from pydantic_core import PydanticCustomError

TITLE_LENGTH_MAX = 80
NOTE_LENGTH_MAX = 500
PERSON_COUNT_MAX = 100
# The largest whole number that SQLite can hold.
ID_MAX = 2**63 - 1

# ==================== HELPERS ====================


def _whole_minute_in_utc(moment: datetime) -> datetime:
    """Give the time in UTC, and refuse a time with seconds.

    Functional: The reason shows beside the field as input.invalid.
    Technical: Converts first, so that the check sees the time that is stored.
    Errors: PydanticCustomError (seconds, or UTC cannot hold the time).
    """
    try:
        utc = moment.astimezone(UTC)
    except OverflowError as error:
        # The first and the last dates of the calendar can fall outside of it in UTC.
        kind, reason = "time_range", "This date is out of range."
        raise PydanticCustomError(kind, reason) from error
    if utc.second != 0 or utc.microsecond != 0:
        kind, reason = "whole_minute", "Use whole minutes, without seconds."
        raise PydanticCustomError(kind, reason)
    return utc


def _no_repeats(numbers: tuple[int, ...]) -> tuple[int, ...]:
    """Refuse a list that names one thing two times.

    Functional: The reason shows beside the field as input.invalid.
    Technical: A set drops repeats, so it is then shorter than the list.
    Errors: PydanticCustomError.
    """
    if len(set(numbers)) != len(numbers):
        kind, reason = "repeated", "Name each one only once."
        raise PydanticCustomError(kind, reason)
    return numbers


# ==================== CORE ====================


# :::sch:::in:::
type DbId = Annotated[int, Field(ge=1, le=ID_MAX)]

# :::sch:::in:::
type WholeMinute = Annotated[AwareDatetime, AfterValidator(_whole_minute_in_utc)]

# :::sch:::in:::
type Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_LENGTH_MAX)
]

# :::sch:::in:::
type Note = Annotated[str, StringConstraints(max_length=NOTE_LENGTH_MAX)]

# :::sch:::in:::
type PersonIds = Annotated[
    tuple[DbId, ...], Field(max_length=PERSON_COUNT_MAX), AfterValidator(_no_repeats)
]

# :::sch:::in:::
# Weekdays, 0 is Monday.
type Weekdays = Annotated[
    tuple[Annotated[int, Field(ge=0, le=6)], ...],
    Field(min_length=1, max_length=7),
    AfterValidator(_no_repeats),
]
