"""Intent: Calculate the dates of a repeat."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from meetplan.series.errors import SeriesDatesInvalidError
from meetplan.series.schemas import Repeat, SeriesInput
from meetplan.times import local_moment, read_date

# ==================== HELPERS ====================


def _out_of_range(field: str) -> SeriesDatesInvalidError:
    """Give the error for a date that the calendar cannot hold."""
    return SeriesDatesInvalidError(details={field: "This date is out of range."})


def _one_year_after(day: date) -> date:
    """Give the same date in the next year.

    Functional: For 29 February, 28 February. In the last year, the last date there is.
    Technical: Replaces the year.
    """
    if day.year == date.max.year:
        return date.max
    if (day.month, day.day) == (2, 29):
        return date(day.year + 1, 2, 28)
    return day.replace(year=day.year + 1)


def _checked_last_date(text: str, first_day: date) -> date:
    """Read the last date of a repeat.

    Functional: Not before the first date, and at most one year after it.
    Technical: Checks the form, then both limits.
    Errors: SeriesDatesInvalidError.
    """
    last_day = read_date(text)
    if last_day is None:
        reason = "Use a real date in the form YYYY-MM-DD."
    elif last_day < first_day:
        reason = "Do not end before the first date."
    elif last_day > _one_year_after(first_day):
        reason = "End at most one year after the first date."
    else:
        return last_day
    raise SeriesDatesInvalidError(details={"last_date": reason})


# ==================== CORE ====================


# :::bl:::
def local_time_of(moment: datetime, time_zone: str) -> datetime:
    """Give a stored time as local time in a zone.

    Functional: The first and the last times of the calendar can be refused.
    Technical: Converts with ZoneInfo.
    Errors: SeriesDatesInvalidError.
    """
    try:
        return moment.astimezone(ZoneInfo(time_zone))
    except OverflowError as error:
        raise _out_of_range(field="starts_at") from error


# :::bl:::
def day_before(day: date) -> date:
    """Give the date before a date. The first date of the calendar stays."""
    return date.fromordinal(max(date.min.toordinal(), day.toordinal() - 1))


# :::bl:::
# same local time
def times_on(day: date, repeat: Repeat) -> tuple[datetime, datetime]:
    """Give the start and the end, in UTC, of the meeting of a repeat on one date.

    Functional: The local start time and the length stay, also when the clocks change.
    Technical: Converts the local start of this date, then adds the length.
    Errors: SeriesDatesInvalidError.
    """
    start_time = time.fromisoformat(repeat.start_time)
    try:
        starts_at = local_moment(day, start_time, ZoneInfo(repeat.time_zone))
        return starts_at, starts_at + timedelta(minutes=repeat.minutes)
    except OverflowError as error:
        raise _out_of_range(field="last_date") from error


# :::bl:::
def repeat_of(data: SeriesInput, time_zone: str) -> Repeat:
    """Give the repeat that the first meeting of the input describes.

    Functional: The weekday of the first date must be one of the days.
    Technical: Takes the local date, start and length in the zone, then checks the dates.
    Errors: SeriesDatesInvalidError.
    """
    first = local_time_of(data.starts_at, time_zone)
    if first.weekday() not in data.days:
        reason = "Include the weekday of the first date."
        raise SeriesDatesInvalidError(details={"days": reason})
    _checked_last_date(data.last_date, first.date())
    return Repeat(
        days=tuple(sorted(data.days)),
        start_time=f"{first:%H:%M}",
        minutes=(data.ends_at - data.starts_at) // timedelta(minutes=1),
        time_zone=time_zone,
        last_date=data.last_date,
    )


# :::bl:::
def repeat_dates(first_day: date, repeat: Repeat) -> list[date]:
    """Give every date from the first to the last one whose weekday is in the days.

    Functional: Both ends count.
    Technical: Counts with day numbers, which cannot leave the calendar.
    Limits: At most one year and a day.
    """
    last_day = date.fromisoformat(repeat.last_date)
    numbers = range(first_day.toordinal(), last_day.toordinal() + 1)
    all_days = (date.fromordinal(number) for number in numbers)
    return [day for day in all_days if day.weekday() in repeat.days]
