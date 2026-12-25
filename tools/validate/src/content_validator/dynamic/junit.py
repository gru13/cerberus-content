"""Intent: Read the JUnit reports of one test run from a container."""

from typing import Literal

from defusedxml import DefusedXmlException, ElementTree

from content_validator.contract.patterns import matches
from content_validator.dynamic.runner import DOCKER_SECONDS_MAX, Docker

REPORT_BYTES_MAX = 10 * 1024 * 1024
REPORTS_MAX = 100
FIND_ARGS = ["find", ".", "-type", "d", "(", "-name", "node_modules", "-o", "-name", ".venv", ")"]
FIND_ARGS += ["-prune", "-o", "-type", "f", "-name", "*.xml", "-print0"]

type Outcome = Literal["passed", "failed", "skipped"]

# ==================== CORE ====================


# :::srv:::read:::
def list_reports(docker: Docker, name: str, workdir: str, pattern: str) -> list[str] | None:
    """Return the report files below the workdir, or None if the list fails.

    Functional: Paths are relative to the workdir. Links are not followed.
    Technical: `find` runs in the container; the pattern is matched on the host.
    """
    found = docker(["exec", "-w", workdir, name, *FIND_ARGS], DOCKER_SECONDS_MAX)
    if found.code != 0 or found.truncated:
        return None
    paths = found.output.decode("utf-8", errors="replace").split("\0")
    return [p for p in paths if p and matches([pattern], p.removeprefix("./"))]


# :::bl:::
def parse_report(data: bytes) -> list[tuple[str, Outcome]] | None:
    """Return each test with its result, or None if the XML is not valid.

    Functional: A test with `failure` or `error` is failed; with `skipped`, skipped.
    Technical: defusedxml refuses entity tricks. The test id is `classname::name`.
    """
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError, DefusedXmlException, LookupError, ValueError:
        return None
    tests: list[tuple[str, Outcome]] = []
    for case in root.iter("testcase"):
        tags = {child.tag for child in case}
        outcome: Outcome = "skipped" if "skipped" in tags else "passed"
        if tags & {"failure", "error"}:
            outcome = "failed"
        tests.append((f"{case.get('classname', '')}::{case.get('name', '')}", outcome))
    return tests


# :::srv:::read:::
def read_reports(
    docker: Docker, name: str, workdir: str, paths: list[str]
) -> list[tuple[str, Outcome]] | None:
    """Read and join the tests of all report files, or None if one is not readable.

    Functional: One bad file makes the whole result bad.
    Technical: `cat` in the container, because the host cannot share /tmp with Docker.
    Limits: 100 files; 10 MiB for each file.
    """
    if len(paths) > REPORTS_MAX:
        return None
    tests: list[tuple[str, Outcome]] = []
    for path in paths:
        args = ["exec", "-w", workdir, name, "cat", path]
        done = docker(args, DOCKER_SECONDS_MAX, REPORT_BYTES_MAX)
        parsed = None if done.code != 0 or done.truncated else parse_report(done.output)
        if parsed is None:
            return None
        tests += parsed
    return tests
