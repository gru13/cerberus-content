"""Intent: List what a project folder holds."""

import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from content_validator.contract.errors import FileReadError

SKIPPED_DIRS = frozenset({".git", "node_modules", ".venv", "__pycache__"})

# ==================== DATA ====================


# :::sch:::out:::
class ProjectFiles(BaseModel):
    """Paths relative to the project root, with `/`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    files: list[str]
    links: list[str]


# ==================== HELPERS ====================


def _stop_walk(error: OSError) -> None:
    """Stop the walk when a folder cannot be read; `os.walk` ignores this by default."""
    raise FileReadError(details={"reason": "A folder of the project is not readable."}) from error


# ==================== CORE ====================


# :::srv:::read:::
def walk_project(root: Path) -> ProjectFiles:
    """List every regular file and every symlink of a project.

    Functional: Does not follow links. Does not look inside the skipped folders.
    Technical: `os.walk` puts a link to a folder in the folder list, so both lists are checked.
    Errors: FileReadError (a folder cannot be read).
    """
    files: list[str] = []
    links: list[str] = []
    for folder, dir_names, file_names in os.walk(root, onerror=_stop_walk, followlinks=False):
        for name in dir_names + file_names:
            path = Path(folder) / name
            if path.is_symlink():
                links.append(path.relative_to(root).as_posix())
            elif path.is_file():
                files.append(path.relative_to(root).as_posix())
        dir_names[:] = [name for name in dir_names if name not in SKIPPED_DIRS]
    return ProjectFiles(files=sorted(files), links=sorted(links))
