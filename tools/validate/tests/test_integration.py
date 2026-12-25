"""Intent: Validate real projects in Docker, one for each failure that must be found."""

import json
import shutil
import subprocess
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from conftest import copy_template
from content_validator.dynamic import runs
from content_validator.report import Report, render
from content_validator.service import validate_project

# Docker from snap cannot read the host /tmp, so the projects go below this ignored folder.
BUILD_ROOT = Path(__file__).parents[1] / ".pytest_cache" / "projects"
BUILDS_AT_ONE_TIME = 3


def _has_docker() -> bool:
    program = shutil.which("docker")
    if program is None:
        return False
    return subprocess.run([program, "version"], capture_output=True, check=False).returncode == 0  # noqa: S603


pytestmark = [
    pytest.mark.docker,
    pytest.mark.skipif(not _has_docker(), reason="Docker is not available."),
]


def _tasks(run_command: str) -> str:
    tests = "python -m pytest --junitxml=reports/junit.xml"
    tasks = [
        {"label": "run-project", "command": run_command, "options": {"cwd": "src"}},
        {"label": "run-tests", "command": tests},
    ]
    return json.dumps({"version": "2.0.0", "tasks": tasks})


RANDOM_TEST = """import random

import pytest


@pytest.mark.parametrize("number", range(32))
def test_coin(number):
    assert random.random() < 0.5
"""
NETWORK_TEST = """from urllib.request import urlopen


def test_needs_the_network():
    urlopen("http://example.com", timeout=5)
"""
SERVER_MAIN = """from greeter.server import create_server

create_server("127.0.0.1", 8000).serve_forever()
"""


def _config(extra: str = "", port: int | None = 8000) -> str:
    preview = f"preview_port: {port}\n" if port else ""
    return f"""name: template
title: Greeter
description: A test copy.
languages: [python]
difficulty: 1
editable: [src/]
workdir: /workspace
test_report: reports/*.xml
{preview}{extra}"""


GRADING = "grading_tests: [tests/test_hidden.py]\n"

# case name: (changed files, the checks that must fail)
CASES: dict[str, tuple[dict[str, str], set[str]]] = {
    "good": ({}, set()),
    "failing-test": ({"tests/test_bad.py": "def test_bad():\n    assert False\n"}, {"tests.pass"}),
    "skipped-test": (
        {"tests/test_s.py": "import pytest\n\n\ndef test_s():\n    pytest.skip('no')\n"},
        {"tests.pass"},
    ),
    "loopback-server": ({"src/greeter/__main__.py": SERVER_MAIN}, {"run.project"}),
    "random-test": ({"tests/test_coin.py": RANDOM_TEST}, {"tests.pass", "tests.stable"}),
    "wrong-port": ({"project.yaml": _config(port=9000)}, {"run.project"}),
    "network-test": ({"tests/test_net.py": NETWORK_TEST}, {"tests.pass"}),
    "empty-grading": (
        {"project.yaml": _config(GRADING), "tests/test_hidden.py": "VALUE = 1\n"},
        {"tests.grading"},
    ),
    "good-grading": (
        {
            "project.yaml": _config(GRADING),
            "tests/test_hidden.py": "def test_hidden():\n    assert True\n",
        },
        set(),
    ),
    "good-command": (
        {"project.yaml": _config(port=None), ".vscode/tasks.json": _tasks("echo hello")},
        set(),
    ),
    "failing-command": (
        {"project.yaml": _config(port=None), ".vscode/tasks.json": _tasks("exit 1")},
        {"run.project"},
    ),
    "server-without-port": ({"project.yaml": _config(port=None)}, {"run.project"}),
}


# :::tst:::hlp:::
def _left_behind(name_part: str) -> str:
    program = shutil.which("docker") or "docker"
    found = ""
    for args in (
        ["ps", "--all", "--quiet", "--filter", f"name={name_part}"],
        ["images", "--quiet", f"{name_part}*"],
    ):
        done = subprocess.run([program, *args], capture_output=True, text=True, check=True)  # noqa: S603
        found += done.stdout
    return found


def _make(case: str) -> Path:
    changes = dict(CASES[case][0])
    name = f"it-{case}"
    if "project.yaml" in changes:
        changes["project.yaml"] = changes["project.yaml"].replace("template", name)
    return copy_template(BUILD_ROOT, name, changes)


@pytest.fixture(scope="module")
def reports() -> Iterator[dict[str, Report]]:
    shutil.rmtree(BUILD_ROOT, ignore_errors=True)
    BUILD_ROOT.mkdir(parents=True)
    try:
        with ThreadPoolExecutor(BUILDS_AT_ONE_TIME) as pool:
            done = pool.map(lambda case: validate_project(_make(case)), CASES)
            yield dict(zip(CASES, done, strict=True))
    finally:
        shutil.rmtree(BUILD_ROOT, ignore_errors=True)


# :::tst:::int:::
@pytest.mark.parametrize("case", CASES)
def test_case_fails_only_for_its_reason(reports: dict[str, Report], case: str) -> None:
    report = reports[case]
    print(render(report))
    assert {item.check for item in report.results if item.status == "fail"} == CASES[case][1]
    assert _left_behind(f"cerberus-validate-it-{case}-") == ""


def test_time_limit_stops_the_test_process(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runs, "TEST_SECONDS_MAX", 5)
    sleeper = "import time\n\n\ndef test_hang():\n    time.sleep(600)\n"
    project = copy_template(BUILD_ROOT, "it-hang", {"tests/test_hang.py": sleeper})
    try:
        report = validate_project(project)
    finally:
        shutil.rmtree(project)
    print(render(report))
    found = {item.check: item for item in report.results}
    assert "longer than 5 s" in found["tests.pass"].details[0]
    assert _left_behind("cerberus-validate-it-hang-") == ""
