"""Intent: Start the web app that the server runs."""

import os
from pathlib import Path

from meetplan.clock import Clock
from meetplan.factory import create_app

# This file is in <project>/api/src/meetplan/.
DATABASE_PATH_DEFAULT = Path(__file__).resolve().parents[3] / "data" / "meetplan.db"

# :::app:::
# Why: tests use `create_app` in factory.py, because this import makes the database file.
app = create_app(Path(os.environ.get("MEETPLAN_DB") or DATABASE_PATH_DEFAULT), Clock())
