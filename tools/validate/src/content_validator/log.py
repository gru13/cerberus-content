"""Intent: Write the JSON log lines of the validator."""

import json
import sys
from datetime import UTC, datetime

from content_validator.report import Report

LEVELS = {"pass": "info", "skip": "info", "warn": "warning", "fail": "error"}

# ==================== CORE ====================


# :::inf:::
def log_event(
    level: str,
    event: str,
    message: str,
    project: str,
    trace_id: str,
) -> None:
    """Write one log entry to stderr as a JSON line.

    Functional: The entry holds the triple: the validator validates the project.
    Technical: `json.dumps` escapes every value, so a value cannot add a line.
    """
    entry = {
        "ts": datetime.now(UTC).isoformat(),
        "level": level,
        "msg": message,
        "event": event,
        "subject": {"type": "Service", "id": "validator"},
        "predicate": "validates",
        "object": {"type": "Project", "id": project},
        "trace_id": trace_id,
    }
    print(json.dumps(entry), file=sys.stderr, flush=True)


# :::inf:::
def log_report(report: Report, trace_id: str) -> None:
    """Log each check result, then the result of the validation.

    Functional: Logs no details and no output, because they can hold project text.
    Technical: One `project.check.<status>` event for each check.
    """
    for item in report.results:
        message = f"{item.check}: {item.message}"
        event = f"project.check.{item.status}"
        log_event(LEVELS[item.status], event, message, report.project, trace_id)
    word = "passes" if report.passed else "fails"
    log_event(
        "info" if report.passed else "error",
        "project.validate.pass" if report.passed else "project.validate.fail",
        f"The project {word} validation.",
        report.project,
        trace_id,
    )
