"""Intent: Validate one project folder, from the static checks to the dynamic checks."""

from pathlib import Path

from content_validator.dynamic.runner import Docker, run_docker
from content_validator.dynamic.service import DYNAMIC_CHECKS, run_dynamic
from content_validator.errors import UsageError
from content_validator.report import Report, skipped
from content_validator.static.service import run_static

# ==================== CORE ====================


# :::srv:::flow:::
def validate_project(
    project: Path, *, static_only: bool = False, docker: Docker = run_docker
) -> Report:
    """Run all checks on one project and return the report.

    Functional: Dynamic checks give skip when a static check fails, or with `static_only`.
    Technical: The dynamic checks run only on a folder that the static checks accept.
    Errors: ValidatorError (bad path, or the validator or Docker cannot work).
    """
    root = project.resolve()
    if not root.is_dir():
        raise UsageError(details={"project": "The path is not a folder."})
    static = run_static(root)
    report = Report(project=root.name, results=static.results)
    reason = "The option --static-only skips this check." if static_only else ""
    if not report.passed:
        reason = "A static check fails."
    if reason or static.config is None or static.tasks is None:
        results = static.results + [skipped(check, reason) for check in DYNAMIC_CHECKS]
    else:
        results = static.results + run_dynamic(
            root, static.config, static.tasks, static.files, docker
        )
    return Report(project=root.name, results=results)
