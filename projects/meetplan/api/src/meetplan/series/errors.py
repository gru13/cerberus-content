"""Intent: Define the errors of the repeating meetings."""

from meetplan.errors import MeetplanError


class SeriesDatesInvalidError(MeetplanError):
    """A repeat whose days or dates cannot be used."""

    code = "series.dates_invalid"
    message = "These days or dates cannot be used for a repeat."
    http_status = 422


class SeriesDateMovedError(MeetplanError):
    """A change of a repeat that moves the chosen meeting to another day."""

    code = "series.date_moved"
    message = "A change of several meetings cannot move them to another day."
    http_status = 422


class SeriesNotFoundError(MeetplanError):
    """A request for a repeat, or a meeting of it, that does not exist."""

    code = "series.not_found"
    message = "This repeating meeting does not exist. It may have been deleted."
    http_status = 404


class SeriesRoomTakenError(MeetplanError):
    """A repeat that needs a room on a date when another meeting has it."""

    code = "series.room_taken"
    message = "The room is taken on some of the dates."
    http_status = 409
