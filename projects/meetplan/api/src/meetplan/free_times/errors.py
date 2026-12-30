"""Intent: Define the errors of the search for a free time."""

from meetplan.errors import MeetplanError


class DatesInvalidError(MeetplanError):
    """A search with dates that cannot be used."""

    code = "dates.invalid"
    message = "These dates are not valid. Choose 1 to 7 days."
    http_status = 422
