"""Intent: Share the test fixtures."""

import shutil
from pathlib import Path

import pytest

TEMPLATE = Path(__file__).parents[3] / "projects" / "_template"


# :::tst:::hlp:::
def copy_template(parent: Path, name: str, changes: dict[str, str]) -> Path:
    """Copy the template project to `parent/name` and write the changed files."""
    project = parent / name
    ignored = shutil.ignore_patterns("__pycache__", ".pytest_cache", "reports", ".venv")
    shutil.copytree(TEMPLATE, project, ignore=ignored)
    config = (project / "project.yaml").read_text(encoding="utf-8")
    (project / "project.yaml").write_text(
        config.replace("name: template", f"name: {name}"), encoding="utf-8"
    )
    for path, text in changes.items():
        (project / path).parent.mkdir(parents=True, exist_ok=True)
        (project / path).write_text(text, encoding="utf-8")
    return project


@pytest.fixture
def project(tmp_path: Path) -> Path:
    return copy_template(tmp_path, "demo", {})
