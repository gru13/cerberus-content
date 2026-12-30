"""Intent: Offer the search for a free time over HTTP."""

from fastapi import APIRouter, Request

from meetplan.free_times import service
from meetplan.free_times.schemas import FreeTimesInput, FreeTimesView

router = APIRouter(prefix="/api")

# ==================== CORE ====================


# :::rt:::
# a read, sent as POST
@router.post("/free-times")
def find_free_times(request: Request, data: FreeTimesInput) -> FreeTimesView:
    """Suggest times at which the chosen people are free."""
    state = request.app.state
    return service.find_free_times(state.database_path, state.clock, data)
