"""Intent: Define the errors of the meetings."""

from meetplan.errors import MeetplanError


class MeetingLengthInvalidError(MeetplanError):
    """A meeting that is too short, too long, or ends before it starts."""

    code = "meeting.length_invalid"
    message = "A meeting is 15 minutes to 12 hours long."
    http_status = 422


class PersonUnknownError(MeetplanError):
    """A request that names a person who does not exist."""

    code = "person.unknown"
    message = "This person is not known."
    http_status = 422


class RoomUnknownError(MeetplanError):
    """A request that names a room that does not exist."""

    code = "room.unknown"
    message = "This room is not known."
    http_status = 422


class RangeInvalidError(MeetplanError):
    """A list request with a time range that is empty, turned around, or too long."""

    code = "range.invalid"
    message = "The end must be after the start, and at most 7 days after it."
    http_status = 422


class MeetingNotFoundError(MeetplanError):
    """A request for a meeting that does not exist."""

    code = "meeting.not_found"
    message = "This meeting does not exist. It may have been deleted."
    http_status = 404


class RoomTakenError(MeetplanError):
    """A booking of a room that has another meeting at that time."""

    code = "room.taken"
    message = "The room is taken at this time."
    http_status = 409


class RoomTooSmallError(MeetplanError):
    """A booking with more people than the room has seats."""

    code = "room.too_small"
    message = "The room does not have enough seats."
    http_status = 409


class MeetingChangedError(MeetplanError):
    """A change or delete that was made for an older version of the meeting."""

    code = "meeting.changed"
    message = "Somebody changed this meeting in the meantime. Load it again."
    http_status = 409


class AnswerNotInvitedError(MeetplanError):
    """An answer of a person who is not invited to the meeting."""

    code = "answer.not_invited"
    message = "Only an invited person can answer."
    http_status = 409


class AnswerOrganiserError(MeetplanError):
    """An answer of the organiser, who always takes part."""

    code = "answer.organiser"
    message = "The organiser always takes part and cannot answer."
    http_status = 409
