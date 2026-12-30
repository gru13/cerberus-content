"""Intent: Build the web app from its parts."""

from pathlib import Path

from fastapi import FastAPI

from meetplan.clock import Clock
from meetplan.database import create_tables, make_folder, writing
from meetplan.error_answers import add_error_handlers
from meetplan.example.save import save_example
from meetplan.free_times.router import router as free_times_router
from meetplan.meetings.router import router as meetings_router
from meetplan.search.router import router as search_router
from meetplan.series.router import router as series_router
from meetplan.team.router import router as team_router

# ==================== CORE ====================


# :::fac:::
def create_app(database_path: Path, clock: Clock, *, with_example: bool = True) -> FastAPI:
    """Make the web app.

    Functional: The database, its tables, and the team are ready before the first request.
    A new database also gets the example meetings, unless `with_example` is off.
    Technical: Makes all of it in one write. Keeps the path and the clock on `app.state`.
    Errors: DatabaseFailedError (the database cannot be made or opened).
    """
    make_folder(database_path)
    with writing(database_path) as connection:
        create_tables(connection)
        save_example(connection, clock.now(), with_meetings=with_example)
    app = FastAPI(title="meetplan")
    app.state.database_path = database_path
    app.state.clock = clock
    app.include_router(team_router)
    app.include_router(meetings_router)
    app.include_router(free_times_router)
    app.include_router(series_router)
    app.include_router(search_router)
    add_error_handlers(app)
    return app
