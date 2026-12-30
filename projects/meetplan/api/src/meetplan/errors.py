"""Intent: Define the errors that all parts of meetplan share."""

from typing import ClassVar


class MeetplanError(Exception):
    """The base of all meetplan errors: a fixed code, message, and HTTP status."""

    code: ClassVar[str] = "meetplan.error"
    message: ClassVar[str] = "The meeting planner has an error."
    http_status: ClassVar[int] = 500

    def __init__(self, *, details: dict[str, str] | None = None) -> None:
        """Keep a copy of the details; no details gives an empty dictionary."""
        super().__init__(self.message)
        self.details = dict(details or {})


class InputInvalidError(MeetplanError):
    """The request has a missing, wrong, or extra value."""

    code = "input.invalid"
    message = "Some of the input is not valid."
    http_status = 422


class DatabaseFailedError(MeetplanError):
    """The database file cannot be opened, read, or changed."""

    code = "database.failed"
    message = "The data could not be read or saved. Try again."
    http_status = 503


class DateInvalidError(MeetplanError):
    """A week request with a date that cannot be used."""

    code = "week.date_invalid"
    message = "This week is not valid. Use the date of a Monday in the form YYYY-MM-DD."
    http_status = 422


class TimeZoneUnknownError(MeetplanError):
    """A week request with a time zone name that does not exist."""

    code = "time_zone.unknown"
    message = "This time zone is not known. Use a name such as Europe/Berlin."
    http_status = 422
