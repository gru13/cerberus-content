"""Intent: Offer the meetings over HTTP."""

from fastapi import APIRouter, Request

from meetplan.meetings import service, weeks
from meetplan.meetings.fields import DbId, WholeMinute
from meetplan.meetings.schemas import (
    AnswerInput,
    ChangeInput,
    CreateInput,
    Meeting,
    MeetingsView,
    WeekView,
)

router = APIRouter(prefix="/api")

# ==================== CORE ====================


# :::rt:::
@router.get("/weeks/{monday}")
def read_week(request: Request, monday: str, person: DbId, tz: str) -> WeekView:
    """Give the meetings of one person in one local week."""
    return weeks.get_week(request.app.state.database_path, monday, tz, person)


# :::rt:::
@router.get("/meetings")
def read_meetings(request: Request, starts_at: WholeMinute, ends_at: WholeMinute) -> MeetingsView:
    """Give the meetings of the team that overlap a time."""
    return service.list_between(request.app.state.database_path, starts_at, ends_at)


# :::rt:::
@router.get("/meetings/{meeting_id}")
def read_meeting(request: Request, meeting_id: DbId) -> Meeting:
    """Give one meeting."""
    return service.get_meeting(request.app.state.database_path, meeting_id)


# :::rt:::
@router.post("/meetings", status_code=201)
def create_meeting(request: Request, data: CreateInput) -> Meeting:
    """Save a new meeting."""
    return service.create(request.app.state.database_path, data)


# :::rt:::
@router.put("/meetings/{meeting_id}")
def change_meeting(request: Request, meeting_id: DbId, data: ChangeInput) -> Meeting:
    """Change a meeting."""
    return service.change(request.app.state.database_path, meeting_id, data)


# :::rt:::
@router.put("/meetings/{meeting_id}/answer")
def answer_meeting(request: Request, meeting_id: DbId, data: AnswerInput) -> Meeting:
    """Save the answer of an invited person."""
    return service.answer(request.app.state.database_path, meeting_id, data)


# :::rt:::
@router.delete("/meetings/{meeting_id}", status_code=204)
def delete_meeting(request: Request, meeting_id: DbId, version: DbId) -> None:
    """Delete a meeting."""
    service.delete(request.app.state.database_path, meeting_id, version)
