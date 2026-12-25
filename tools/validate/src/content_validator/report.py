"""Intent: Define the report of a validation."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

type Status = Literal["pass", "fail", "warn", "skip"]

DETAILS_MAX = 20
LINE_CHARS_MAX = 300

# ==================== DATA ====================


# :::sch:::out:::
class CheckResult(BaseModel):
    """The result of one check."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    check: str
    status: Status
    message: str
    details: list[str] = []
    # Output of the project. It goes into the readable report only, never into a log.
    output: str = ""


# :::sch:::out:::
class Report(BaseModel):
    """All results for one project."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    project: str
    results: list[CheckResult]

    @property
    def passed(self) -> bool:
        """Return True when no check fails."""
        return all(result.status != "fail" for result in self.results)


# ==================== HELPERS ====================


def clean_line(text: str) -> str:
    """Make one line of project text safe to print.

    Functional: A file name or an output line cannot add lines or terminal codes.
    Technical: Replaces each character that is not printable, then cuts the line.
    Limits: 300 characters.
    """
    return "".join(char if char.isprintable() else "?" for char in text)[:LINE_CHARS_MAX]


# ==================== CORE ====================


# :::bl:::
def result(check: str, problems: list[str], good: str, bad: str, status: Status) -> CheckResult:
    """Make a pass result when there are no problems, or else a result with `status`.

    Functional: The problems become the details of the result.
    Technical: Picks the message and the status from the problem list.
    """
    if not problems:
        return CheckResult(check=check, status="pass", message=good)
    return CheckResult(check=check, status=status, message=bad, details=problems)


# :::bl:::
def skipped(check: str, reason: str) -> CheckResult:
    """Make a skip result."""
    return CheckResult(check=check, status="skip", message=reason)


# :::bl:::
def render(report: Report) -> str:
    """Return the report as text for a person.

    Functional: One line for each check, then details and output, then PASS or FAIL.
    Technical: Every line goes through `clean_line`. The `|` mark stops CI from reading
        an output line as a command.
    Limits: 20 details for each check.
    """
    lines = [f"Project: {report.project}"]
    for item in report.results:
        lines.append(f"{item.status:<4}  {item.check:<18} {item.message}")
        lines += [f"      - {detail}" for detail in item.details[:DETAILS_MAX]]
        if len(item.details) > DETAILS_MAX:
            lines.append(f"      - and {len(item.details) - DETAILS_MAX} more")
        lines += [f"      | {line}" for line in item.output.split("\n") if item.output]
    lines.append("PASS" if report.passed else "FAIL")
    return "\n".join(clean_line(line) for line in lines)
