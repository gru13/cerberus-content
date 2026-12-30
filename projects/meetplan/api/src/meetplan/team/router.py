"""Intent: Offer the team over HTTP."""

from fastapi import APIRouter, Request

from meetplan.database import reading
from meetplan.team import store
from meetplan.team.schemas import PeopleView, RoomsView

router = APIRouter(prefix="/api")

# ==================== CORE ====================


# :::rt:::
@router.get("/people")
def read_people(request: Request) -> PeopleView:
    """Give all people."""
    with reading(request.app.state.database_path) as connection:
        return PeopleView(people=store.list_people(connection))


# :::rt:::
@router.get("/rooms")
def read_rooms(request: Request) -> RoomsView:
    """Give all rooms."""
    with reading(request.app.state.database_path) as connection:
        return RoomsView(rooms=store.list_rooms(connection))
