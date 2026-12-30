"""Intent: Describe the data of the meetings."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from meetplan.meetings.fields import DbId, Note, PersonIds, Title, WholeMinute

MODEL_CONFIG = ConfigDict(extra="forbid", frozen=True)

type Answer = Literal["accepted", "declined", "waiting"]

# ==================== DATA ====================


# :::sch:::
class Invitation(BaseModel):
    """One invited person and the answer of that person."""

    model_config = MODEL_CONFIG

    person_id: int
    answer: Answer


# :::sch:::
class Booking(BaseModel):
    """Everything about a meeting that a write stores, apart from id and version."""

    model_config = MODEL_CONFIG

    title: str
    note: str
    organiser_id: int
    room_id: int | None
    starts_at: datetime
    ends_at: datetime
    invitations: tuple[Invitation, ...]
    # The repeat that this meeting is a date of, and if it was changed on its own since.
    series_id: int | None = None
    changed_alone: bool = False


# :::sch:::out:::
class Meeting(Booking):
    """One stored meeting. The organiser is the first invitation."""

    id: int
    version: int


# :::sch:::in:::
class MeetingFields(BaseModel):
    """What a person gives for a new meeting and for a change. No room means online."""

    model_config = MODEL_CONFIG

    title: Title
    note: Note
    room_id: DbId | None
    starts_at: WholeMinute
    ends_at: WholeMinute
    person_ids: PersonIds


# :::sch:::in:::
class CreateInput(MeetingFields):
    """A new meeting."""

    organiser_id: DbId


# :::sch:::in:::
class ChangeInput(MeetingFields):
    """A change of a meeting, made for the version that the person saw."""

    version: DbId


# :::sch:::in:::
class AnswerInput(BaseModel):
    """The answer of one person, made for the version that the person saw."""

    model_config = MODEL_CONFIG

    person_id: DbId
    answer: Literal["accepted", "declined"]
    version: DbId


# :::sch:::out:::
class MeetingsView(BaseModel):
    """The meetings of one time range."""

    model_config = MODEL_CONFIG

    meetings: list[Meeting]


# :::sch:::out:::
class WeekView(BaseModel):
    """The meetings of one person in one local week."""

    model_config = MODEL_CONFIG

    monday: str
    time_zone: str
    meetings: list[Meeting]
