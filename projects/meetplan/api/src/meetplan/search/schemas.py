"""Intent: Describe the data of the search for meetings."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from meetplan.meetings.schemas import Meeting

MODEL_CONFIG = ConfigDict(extra="forbid", frozen=True)

type When = Literal["upcoming", "past"]

# ==================== DATA ====================


# :::sch:::in:::
class SearchInput(BaseModel):
    """What a person searches for. Empty values do not filter."""

    model_config = MODEL_CONFIG

    text: str = ""
    person_id: int | None = None
    # A room id as text, or "online".
    room: str | None = None
    when: When = "upcoming"


# :::sch:::out:::
class SearchView(BaseModel):
    """The first meetings that fit, and if there are more."""

    model_config = MODEL_CONFIG

    meetings: list[Meeting]
    more: bool
