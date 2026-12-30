"""Intent: Offer the repeating meetings over HTTP."""

from fastapi import APIRouter, Request

from meetplan.meetings.fields import DbId
from meetplan.series import changes, service
from meetplan.series.schemas import Series, SeriesChangeInput, SeriesInput, SeriesMeetingsView

router = APIRouter(prefix="/api")

# ==================== CORE ====================


# :::rt:::
@router.post("/series", status_code=201)
def create_series(request: Request, data: SeriesInput) -> SeriesMeetingsView:
    """Save a repeating meeting."""
    return service.create_series(request.app.state.database_path, data)


# :::rt:::
@router.get("/series/{series_id}")
def read_series(request: Request, series_id: DbId) -> Series:
    """Give one repeat."""
    return service.get_series(request.app.state.database_path, series_id)


# :::rt:::
@router.put("/series/{series_id}")
def change_series(request: Request, series_id: DbId, data: SeriesChangeInput) -> SeriesMeetingsView:
    """Change a meeting of a repeat and the later ones."""
    return changes.change_series(request.app.state.database_path, series_id, data)


# :::rt:::
@router.delete("/series/{series_id}", status_code=204)
def delete_series(request: Request, series_id: DbId, meeting_id: DbId, version: DbId) -> None:
    """Delete a meeting of a repeat and the later ones."""
    changes.delete_series(request.app.state.database_path, series_id, meeting_id, version)
