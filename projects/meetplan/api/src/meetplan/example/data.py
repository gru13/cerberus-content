"""Intent: Hold the example meetings."""

from datetime import time

from pydantic import BaseModel, ConfigDict

from meetplan.example.team import ASHA, BANYAN, LENA, MEERA, NEEM, ONLINE, RAVI, STUDIO, TOM

# The zone in which the times of the example week are written.
ZONE_NAME = "Asia/Kolkata"

MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY = 0, 1, 2, 3, 4

# ==================== DATA ====================


# :::sch:::
class ExampleMeeting(BaseModel):
    """One meeting of the example week. Everyone not named as waiting or declined accepted."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    day: int
    start: time
    end: time
    title: str
    note: str
    room_id: int | None
    organiser_id: int
    accepted: tuple[int, ...] = ()
    waiting: tuple[int, ...] = ()
    declined: tuple[int, ...] = ()
    # More than one week makes a repeat.
    weeks: int = 1


# The meetings of one week, Monday to Friday.
MEETINGS = (
    ExampleMeeting(
        day=MONDAY,
        start=time(10, 0),
        end=time(11, 0),
        weeks=8,
        title="Monday planning",
        note="Agree on the goals of the week.",
        room_id=BANYAN,
        organiser_id=ASHA,
        accepted=(MEERA, RAVI),
    ),
    ExampleMeeting(
        day=MONDAY,
        start=time(14, 30),
        end=time(15, 30),
        title="Release check",
        note="Go through the open points before the release.",
        room_id=STUDIO,
        organiser_id=ASHA,
        accepted=(TOM, LENA),
    ),
    ExampleMeeting(
        day=MONDAY,
        start=time(16, 0),
        end=time(16, 30),
        title="Asha and Meera",
        note="Weekly talk, just the two of us.",
        room_id=NEEM,
        organiser_id=ASHA,
        accepted=(MEERA,),
    ),
    ExampleMeeting(
        day=TUESDAY,
        start=time(9, 30),
        end=time(10, 30),
        title="Design review",
        note="Look at the new screens together.",
        room_id=BANYAN,
        organiser_id=MEERA,
        accepted=(ASHA, RAVI),
    ),
    ExampleMeeting(
        day=TUESDAY,
        start=time(10, 30),
        end=time(11, 15),
        title="Interview: backend",
        note="Read the CV before the talk.",
        room_id=BANYAN,
        organiser_id=RAVI,
        accepted=(ASHA,),
    ),
    ExampleMeeting(
        day=TUESDAY,
        start=time(15, 0),
        end=time(16, 0),
        title="Customer call",
        note="Notes go in the customer file.",
        room_id=ONLINE,
        organiser_id=TOM,
        accepted=(ASHA,),
    ),
    ExampleMeeting(
        day=WEDNESDAY,
        start=time(10, 0),
        end=time(11, 30),
        title="Budget for next year",
        note="Bring the numbers of each team.",
        room_id=STUDIO,
        organiser_id=MEERA,
        accepted=(ASHA,),
    ),
    ExampleMeeting(
        day=WEDNESDAY,
        start=time(11, 0),
        end=time(12, 0),
        title="Hiring sync",
        note="Where each open role stands.",
        room_id=NEEM,
        organiser_id=RAVI,
        waiting=(ASHA,),
    ),
    ExampleMeeting(
        day=WEDNESDAY,
        start=time(14, 30),
        end=time(15, 15),
        title="API walk-through",
        note="Lena shows how the API fits together.",
        room_id=BANYAN,
        organiser_id=LENA,
        accepted=(ASHA, TOM),
    ),
    ExampleMeeting(
        day=THURSDAY,
        start=time(9, 0),
        end=time(9, 45),
        title="Office move",
        note="Who packs what, and when.",
        room_id=STUDIO,
        organiser_id=RAVI,
        declined=(ASHA,),
    ),
    ExampleMeeting(
        day=THURSDAY,
        start=time(11, 0),
        end=time(12, 30),
        title="Workshop: error messages",
        note="Bring one message that confused you.",
        room_id=STUDIO,
        organiser_id=ASHA,
        accepted=(MEERA, RAVI),
    ),
    ExampleMeeting(
        day=THURSDAY,
        start=time(16, 0),
        end=time(17, 0),
        title="Sprint demo",
        note="Show what works now.",
        room_id=STUDIO,
        organiser_id=ASHA,
        accepted=(MEERA, RAVI, TOM),
        waiting=(LENA,),
    ),
    ExampleMeeting(
        day=FRIDAY,
        start=time(10, 0),
        end=time(10, 30),
        title="Coffee with Ravi",
        note="No agenda.",
        room_id=ONLINE,
        organiser_id=RAVI,
        accepted=(ASHA,),
    ),
    ExampleMeeting(
        day=FRIDAY,
        start=time(14, 30),
        end=time(15, 30),
        title="Plan the first quarter",
        note="Collect ideas for January to March.",
        room_id=BANYAN,
        organiser_id=LENA,
        accepted=(TOM,),
        waiting=(ASHA,),
    ),
)
