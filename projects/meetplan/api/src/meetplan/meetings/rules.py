"""Intent: Check the rules of a meeting, without the database."""

from collections.abc import Collection, Iterable
from datetime import datetime, timedelta

from meetplan.meetings.errors import (
    MeetingLengthInvalidError,
    PersonUnknownError,
    RangeInvalidError,
    RoomTooSmallError,
)
from meetplan.meetings.schemas import Answer, Invitation
from meetplan.team.schemas import Room

LENGTH_MIN = timedelta(minutes=15)
LENGTH_MAX = timedelta(hours=12)
RANGE_MAX = timedelta(days=7)

# ==================== CORE ====================


# :::bl:::
def check_length(starts_at: datetime, ends_at: datetime) -> None:
    """Refuse a meeting that is not 15 minutes to 12 hours long.

    Functional: Also refuses an end before the start.
    Technical: Compares the difference of the two times with both limits.
    Errors: MeetingLengthInvalidError.
    """
    if not LENGTH_MIN <= ends_at - starts_at <= LENGTH_MAX:
        reason = "End 15 minutes to 12 hours after the start."
        raise MeetingLengthInvalidError(details={"ends_at": reason})


# :::bl:::
def check_range(starts_at: datetime, ends_at: datetime) -> None:
    """Refuse a list range that is empty, turned around, or longer than 7 days.

    Functional: Exactly 7 days is allowed.
    Technical: Compares the difference of the two times with zero and RANGE_MAX.
    Errors: RangeInvalidError.
    """
    if not timedelta() < ends_at - starts_at <= RANGE_MAX:
        raise RangeInvalidError


# :::bl:::
# organiser always accepted
def invitations_for(
    organiser_id: int,
    person_ids: Iterable[int],
    before: Iterable[Invitation] = (),
    *,
    time_changed: bool = False,
) -> tuple[Invitation, ...]:
    """Give the invitations of a meeting after a create or a change.

    Functional: The organiser is first and accepted, also when `person_ids` leaves them out.
    New people are waiting. People that stay keep their answer, unless the time changed.
    Technical: Looks up the old answers by person; the others follow in the order of ids.
    """
    kept: dict[int, Answer] = {}
    if not time_changed:
        kept = {invitation.person_id: invitation.answer for invitation in before}
    others = sorted(set(person_ids) - {organiser_id})
    first = Invitation(person_id=organiser_id, answer="accepted")
    rest = (Invitation(person_id=other, answer=kept.get(other, "waiting")) for other in others)
    return (first, *rest)


# :::bl:::
def check_people(
    organiser_id: int, invitations: Iterable[Invitation], known_ids: Collection[int]
) -> None:
    """Refuse an organiser or an invited person who does not exist.

    Functional: `details` names the field of the input that holds the unknown id.
    Technical: Checks the organiser first, then all invited people.
    Errors: PersonUnknownError.
    """
    if organiser_id not in known_ids:
        raise PersonUnknownError(details={"organiser_id": "Choose a person of the team."})
    if any(invitation.person_id not in known_ids for invitation in invitations):
        raise PersonUnknownError(details={"person_ids": "Choose people of the team."})


# :::bl:::
def check_seats(room: Room, invitations: Iterable[Invitation]) -> None:
    """Refuse a room without a seat for everyone who did not decline.

    Functional: The organiser counts too.
    Technical: Counts the invitations that are not declined.
    Errors: RoomTooSmallError.
    """
    needed = sum(1 for invitation in invitations if invitation.answer != "declined")
    if needed > room.seats:
        reason = f"{room.name} has {room.seats} seats, but {needed} people are invited."
        raise RoomTooSmallError(details={"room_id": reason})
