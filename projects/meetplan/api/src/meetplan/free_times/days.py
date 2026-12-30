"""Intent: Read the days that a search covers."""

from datetime import date
from zoneinfo import ZoneInfo

from meetplan.free_times.errors import DatesInvalidError
from meetplan.free_times.schemas import FreeTimesInput, Interval, SearchedDays
from meetplan.times import days_range, read_date, zone_of

DAY_COUNT_MAX = 7

# ==================== HELPERS ====================


def _day_of(text: str, field: str) -> date:
    """Read one date of the input, and name its field when it is wrong.

    Functional: Refuses with DatesInvalidError.
    Technical: Uses `read_date` of times.py.
    """
    day = read_date(text)
    if day is None:
        raise DatesInvalidError(details={field: "Use a real date in the form YYYY-MM-DD."})
    return day


def _time_of_day(day: date, zone: ZoneInfo, field: str) -> Interval:
    """Give the time of one local day, and name its field when the calendar cannot hold it.

    Functional: The first and the last dates of the calendar can be refused.
    Technical: Takes the range of one day.
    Errors: DatesInvalidError.
    """
    found = days_range(day, 1, zone)
    if found is None:
        raise DatesInvalidError(details={field: "This date is out of range."})
    return Interval(starts_at=found[0], ends_at=found[1])


# ==================== CORE ====================


# :::bl:::
def searched_days(data: FreeTimesInput) -> SearchedDays:
    """Give the days of a search, from the first date up to and including the last one.

    Functional: The time goes from local midnight to local midnight in the zone of the input.
    Technical: Checks the dates, then the zone, then the range of the calendar.
    Errors: DatesInvalidError, TimeZoneUnknownError.
    """
    first_day = _day_of(data.from_date, "from_date")
    last_day = _day_of(data.to_date, "to_date")
    day_count = (last_day - first_day).days + 1
    if day_count < 1:
        raise DatesInvalidError(details={"to_date": "Do not end before the first date."})
    if day_count > DAY_COUNT_MAX:
        raise DatesInvalidError(details={"to_date": "Choose at most 7 days."})
    zone = zone_of(data.time_zone)
    first = _time_of_day(first_day, zone, "from_date")
    last = _time_of_day(last_day, zone, "to_date")
    window = Interval(starts_at=first.starts_at, ends_at=last.ends_at)
    return SearchedDays(first_day=first_day, day_count=day_count, window=window)
