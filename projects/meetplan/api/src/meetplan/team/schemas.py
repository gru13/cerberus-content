"""Intent: Describe the data of the team."""

from pydantic import BaseModel, ConfigDict

MODEL_CONFIG = ConfigDict(extra="forbid", frozen=True)

# ==================== DATA ====================


# :::sch:::out:::
class Person(BaseModel):
    """One person of the team. The work times are local, such as "09:00"."""

    model_config = MODEL_CONFIG

    id: int
    name: str
    time_zone: str
    work_start: str
    work_end: str


# :::sch:::out:::
class Room(BaseModel):
    """One meeting room."""

    model_config = MODEL_CONFIG

    id: int
    name: str
    seats: int


# :::sch:::out:::
class PeopleView(BaseModel):
    """All people of the team."""

    model_config = MODEL_CONFIG

    people: list[Person]


# :::sch:::out:::
class RoomsView(BaseModel):
    """All rooms."""

    model_config = MODEL_CONFIG

    rooms: list[Room]
