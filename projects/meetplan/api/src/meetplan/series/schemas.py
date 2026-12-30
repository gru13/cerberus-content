"""Intent: Describe the data of the repeating meetings."""

from pydantic import BaseModel, ConfigDict

from meetplan.meetings.fields import DbId, Weekdays
from meetplan.meetings.schemas import ChangeInput, CreateInput, Meeting

MODEL_CONFIG = ConfigDict(extra="forbid", frozen=True)

# ==================== DATA ====================


# :::sch:::
class Repeat(BaseModel):
    """How a meeting repeats: days (0 is Monday), local start, length, zone, last date."""

    model_config = MODEL_CONFIG

    days: tuple[int, ...]
    start_time: str
    minutes: int
    time_zone: str
    last_date: str


# :::sch:::out:::
class Series(Repeat):
    """One stored repeat."""

    id: int


# :::sch:::out:::
class SeriesMeetingsView(Series):
    """A repeat with the meetings that a call made or changed."""

    meetings: list[Meeting]


# :::sch:::in:::
class SeriesInput(CreateInput):
    """A new repeating meeting. The times are those of the first date."""

    days: Weekdays
    last_date: str


# :::sch:::in:::
class SeriesChangeInput(ChangeInput):
    """A change of one meeting of a repeat and of the later ones."""

    meeting_id: DbId
