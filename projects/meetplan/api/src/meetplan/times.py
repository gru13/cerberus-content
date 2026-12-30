"""Intent: Calculate with the times of the calendar."""

import re
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from meetplan.errors import DateInvalidError, TimeZoneUnknownError

# Only the digits 0 to 9. `date.fromisoformat` alone also takes other forms, such as 20261201.
DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

# ==================== CORE ====================


# :::bl:::
def to_text(moment: datetime) -> str:
    """Write a time as UTC text in whole seconds, such as "2026-12-01T09:00:00Z"."""
    # Why: `strftime` does not fill the years before 1000 with zeros, so the text order breaks.
    return moment.astimezone(UTC).replace(tzinfo=None).isoformat(timespec="seconds") + "Z"


# :::bl:::
def from_text(text: str) -> datetime:
    """Read a time that `to_text` wrote."""
    return datetime.fromisoformat(text)


# :::bl:::
def zone_of(name: str) -> ZoneInfo:
    """Find a time zone by its name, such as "Asia/Kolkata".

    Functional: Refuses an unknown name and a name that is not a safe file name.
    Technical: ZoneInfo reads the zone files of the system, then the `tzdata` package, which
    also has old names such as "Asia/Calcutta". A folder or a long name gives OSError, and a
    path such as "../etc" gives ValueError.
    Errors: TimeZoneUnknownError.
    """
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError) as error:
        raise TimeZoneUnknownError from error


# :::bl:::
def read_date(text: str) -> date | None:
    """Read a date in the exact form YYYY-MM-DD.

    Functional: Gives None for another form and for a date that is not in the calendar.
    Technical: Checks the form with DATE_PATTERN, then the values with `date.fromisoformat`.
    """
    if DATE_PATTERN.fullmatch(text) is None:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


# :::bl:::
def local_moment(day: date, local_time: time, zone: ZoneInfo) -> datetime:
    """Give a local time of a day in UTC."""
    return datetime.combine(day, local_time, zone).astimezone(UTC)


# :::bl:::
def days_range(first_day: date, day_count: int, zone: ZoneInfo) -> tuple[datetime, datetime] | None:
    """Give the start and the end of some local days in a row, both in UTC.

    Functional: From 00:00 of the first day to 00:00 after the last one. The end is not part
    of the days. A day with a clock change is shorter or longer than 24 hours. Gives None
    when the calendar or UTC cannot hold the days.
    Technical: Converts both midnights to UTC on their own, so each gets its own offset.
    """
    try:
        start = local_moment(first_day, time.min, zone)
        end = local_moment(first_day + timedelta(days=day_count), time.min, zone)
    except OverflowError:
        return None
    return start, end


# :::bl:::
def week_range(monday_text: str, zone_name: str) -> tuple[datetime, datetime]:
    """Give the start and the end of a local week, both in UTC.

    Functional: From Monday 00:00 to the next Monday 00:00 in the zone. The end is not part
    of the week. A week with a clock change is shorter or longer than 7 times 24 hours.
    Technical: Reads the date, then takes the range of 7 days.
    Errors: DateInvalidError (not a date, not a Monday, or UTC cannot hold the week),
    TimeZoneUnknownError.
    """
    monday = read_date(monday_text)
    if monday is None or monday.weekday() != 0:
        raise DateInvalidError
    week = days_range(monday, 7, zone_of(zone_name))
    if week is None:
        raise DateInvalidError
    return week
