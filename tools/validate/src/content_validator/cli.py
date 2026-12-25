"""Intent: Give the `validate` command."""

import signal
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import typer

from content_validator.errors import ValidatorError
from content_validator.log import log_event, log_report
from content_validator.report import clean_line, render
from content_validator.service import validate_project

EXIT_FAIL = 1
EXIT_TOOL = 2

# A traceback with local values could show file content.
app = typer.Typer(add_completion=False, pretty_exceptions_enable=False)

# ==================== CORE ====================


# :::app:::
@app.command()
def validate(
    project: Annotated[Path, typer.Argument(help="The project folder, such as projects/name.")],
    static_only: Annotated[bool, typer.Option("--static-only", help="Do not use Docker.")] = False,
) -> None:
    """Check one Cerberus project and print PASS or FAIL.

    Functional: Exit 0 pass, 1 a check fails, 2 bad use or the validator cannot work.
    Technical: SIGTERM acts as Ctrl-C, so CI cancel also removes containers and images.
    """
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    trace_id = uuid4().hex
    name = project.resolve().name
    try:
        report = validate_project(project, static_only=static_only)
    except (ValidatorError, KeyboardInterrupt) as exc:
        stopped = "The user stops the validator."
        text = exc.to_text() if isinstance(exc, ValidatorError) else stopped
        message = exc.message if isinstance(exc, ValidatorError) else stopped
        log_event("error", "project.validate.error", message, name, trace_id)
        for line in text.split("\n"):
            typer.echo(clean_line(line))
        raise typer.Exit(EXIT_TOOL) from exc
    # The log comes first, so PASS or FAIL is the last line in a terminal.
    log_report(report, trace_id)
    typer.echo(render(report))
    raise typer.Exit(0 if report.passed else EXIT_FAIL)
