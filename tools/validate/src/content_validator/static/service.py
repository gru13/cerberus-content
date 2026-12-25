"""Intent: Run every static check of one project."""

from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from content_validator.contract.patterns import matches
from content_validator.contract.schemas import ProjectConfig, ReadonlyList
from content_validator.contract.service import (
    is_editable,
    is_locked,
    load_config,
    load_readonly,
)
from content_validator.errors import ValidatorError
from content_validator.report import CheckResult, result, skipped
from content_validator.static.content import find_localhost, find_secrets
from content_validator.static.walk import ProjectFiles, walk_project
from content_validator.tasks.schemas import TaskFile
from content_validator.tasks.service import load_tasks

REQUIRED_FILES = ("Dockerfile", "README.md", "project.yaml", ".vscode/tasks.json")
CONFIG_CHECKS = (
    "editable.files",
    "editable.patterns",
    "grading.patterns",
    "report.stale",
    "urls.localhost",
)

# ==================== DATA ====================


# :::sch:::out:::
class StaticResult(BaseModel):
    """The results, and what the dynamic checks need."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    results: list[CheckResult]
    config: ProjectConfig | None
    tasks: TaskFile | None
    files: list[str]


# ==================== HELPERS ====================


def _load[Loaded](
    check: str, path: str, root: Path, found: ProjectFiles, load: Callable[[Path], Loaded]
) -> tuple[CheckResult, Loaded | None]:
    """Load one contract file and turn a failure into a check result.

    Functional: A file behind a symlink is not read.
    Technical: Calls `load`; keeps the message and the details of its error.
    """
    if any(path == link or path.startswith(f"{link}/") for link in found.links):
        return skipped(check, "The file is behind a symlink."), None
    try:
        value = load(root)
    except ValidatorError as exc:
        details = [f"{name}: {reason}" for name, reason in exc.details.items()]
        failed = CheckResult(check=check, status="fail", message=exc.message, details=details)
        return failed, None
    return CheckResult(check=check, status="pass", message=f"The file {path} is valid."), value


def _config_results(
    root: Path, files: list[str], config: ProjectConfig, readonly: ReadonlyList
) -> list[CheckResult]:
    """Run the checks that need a valid project.yaml.

    Functional: Covers editable files, patterns, old reports, and localhost calls.
    Technical: Matches each pattern against the file list; O(patterns * files).
    """
    editable = any(is_editable(path, config, readonly) for path in files)
    unused = [p for p in config.editable if not any(matches([p], f) for f in files)]
    missing = [p for p in config.grading_tests if not any(matches([p], f) for f in files)]
    stale = [path for path in files if matches([config.test_report], path)]
    open_files = [path for path in files if not is_locked(path, config, readonly)]
    return [
        result(
            "editable.files",
            [] if editable else ["No file is editable."],
            "A learner can edit one or more files.",
            "The learner cannot edit any file.",
            "fail",
        ),
        result(
            "editable.patterns",
            unused,
            "Each editable pattern matches a file.",
            "An editable pattern matches no file.",
            "warn",
        ),
        result(
            "grading.patterns",
            missing,
            "Each grading_tests pattern matches a file.",
            "A grading_tests pattern matches no file.",
            "fail",
        ),
        result(
            "report.stale",
            stale,
            "The project holds no test report.",
            "The project holds an old test report. Delete it.",
            "fail",
        ),
        result(
            "urls.localhost",
            find_localhost(root, open_files),
            "No browser code calls a local port.",
            "Browser code calls a local port. Use a relative path.",
            "warn",
        ),
    ]


# ==================== CORE ====================


# :::srv:::flow:::
def run_static(root: Path) -> StaticResult:
    """Run all static checks on one project folder.

    Functional: One failure does not hide the next one. A check that needs an unreadable
        config gives skip.
    Technical: Walks the folder one time, then runs each check on the file list.
    Errors: FileReadError or ReadonlyInvalidError (the validator cannot work).
    """
    found = walk_project(root)
    readonly = load_readonly()
    config_result, config = _load("config.valid", "project.yaml", root, found, load_config)
    tasks_result, tasks = _load("tasks.valid", ".vscode/tasks.json", root, found, load_tasks)
    results = [
        result(
            "files.required",
            [path for path in REQUIRED_FILES if path not in found.files],
            "The project has all required files.",
            "A required file is missing.",
            "fail",
        ),
        result(
            "files.links",
            found.links,
            "The project has no symlink.",
            "The project has a symlink. Use a normal file.",
            "fail",
        ),
        config_result,
        tasks_result,
        result(
            "secrets.found",
            find_secrets(root, found.files),
            "The project holds no known secret.",
            "The project holds a possible secret.",
            "fail",
        ),
    ]
    if config is None:
        results += [skipped(check, "The config is not valid.") for check in CONFIG_CHECKS]
    else:
        results += _config_results(root, found.files, config, readonly)
    return StaticResult(results=results, config=config, tasks=tasks, files=found.files)
