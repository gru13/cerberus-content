"""Intent: Test the dynamic checks with a Docker fake."""

import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from content_validator.dynamic import run_project, runner
from content_validator.dynamic.errors import DockerFailedError, DockerUnavailableError
from content_validator.dynamic.junit import parse_report
from content_validator.dynamic.run_project import _listeners, _problem
from content_validator.dynamic.runner import CommandResult, run_docker
from content_validator.dynamic.runs import TestRun, judge_runs
from content_validator.dynamic.service import DYNAMIC_CHECKS
from content_validator.service import validate_project
from fake_docker import FakeDocker

OK = CommandResult(code=0)
BAD = CommandResult(code=1, output=b"last line")
XML = b'<testsuite><testcase classname="c" name="n"/></testsuite>'
TABLE = "  0: {address}:1F40 00000000:0000 {state} 0"


# :::tst:::hlp:::
@pytest.fixture(autouse=True)
def no_listen_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    """The fake never opens a port, so do not wait for one."""
    monkeypatch.setattr(run_project, "RUN_SECONDS_MAX", 0)


def left_behind(docker: FakeDocker) -> set[str]:
    started = {args[args.index("--name") + 1] for args in docker.calls if args[0] == "run"}
    images = {args[args.index("--tag") + 1] for args in docker.calls if args[0] == "build"}
    return (started - set(docker.made("rm"))) | (images - set(docker.made("rmi")))


class _Stuck(subprocess.Popen[bytes]):
    """A `sleep` that stands in for a build client."""

    def __init__(self, args: list[str], **keys: object) -> None:
        super().__init__(["/bin/sleep", "1"], stdout=subprocess.PIPE, start_new_session=True)


# :::tst:::unit:::
@pytest.mark.parametrize("error", [KeyboardInterrupt(), DockerFailedError()])
@pytest.mark.parametrize("step", ["build", "run", "sh", "find"])
def test_every_name_is_removed_after_an_error(
    project: Path, error: BaseException, step: str
) -> None:
    docker = FakeDocker(**{step: error})
    with pytest.raises(type(error)):
        validate_project(project, docker=docker)
    assert docker.made("rmi")
    assert left_behind(docker) == set()


def test_timeout_removes_the_container(project: Path) -> None:
    docker = FakeDocker(sh=CommandResult(code=-9, timed_out=True))
    report = validate_project(project, docker=docker)
    found = {item.check: item for item in report.results}
    assert "longer than 120 s" in found["tests.pass"].details[0]
    assert left_behind(docker) == set()


def test_failed_build_skips_the_rest(project: Path) -> None:
    docker = FakeDocker(build=BAD)
    report = validate_project(project, docker=docker)
    found = {item.check: item for item in report.results}
    assert found["build.image"].output == "last line"
    assert [found[check].status for check in DYNAMIC_CHECKS[1:]] == ["skip"] * 5
    assert docker.made("run") == []
    assert left_behind(docker) == set()


def test_no_daemon_is_an_error(project: Path) -> None:
    with pytest.raises(DockerUnavailableError):
        validate_project(project, docker=FakeDocker(version=BAD))


@pytest.mark.parametrize("step", ["run", "rm", "rmi"])
def test_failed_docker_step_is_an_error(project: Path, step: str) -> None:
    with pytest.raises(DockerFailedError):
        validate_project(project, docker=FakeDocker(**{step: BAD}))


def test_report_in_the_image_is_not_a_result(project: Path) -> None:
    docker = FakeDocker(find=CommandResult(code=0, output=b"./reports/junit.xml\0"))
    report = validate_project(project, docker=docker)
    found = {item.check: item for item in report.results}
    assert "before the run" in found["tests.pass"].details[0]
    assert len(docker.made("sh")) == 1  # only run-project; no test run starts


@pytest.mark.parametrize(
    ("answer", "status", "text"),
    [
        (CommandResult(code=0), "pass", "status 0"),
        (CommandResult(code=1, output=b"boom"), "fail", "status 1"),
        (CommandResult(code=-9, timed_out=True), "fail", "needs preview_port"),
    ],
)
def test_run_project_without_a_port(
    project: Path, answer: CommandResult, status: str, text: str
) -> None:
    config = (project / "project.yaml").read_text(encoding="utf-8")
    (project / "project.yaml").write_text(
        config.replace("preview_port: 8000", ""), encoding="utf-8"
    )
    docker = FakeDocker(sh=answer)
    found = {item.check: item for item in validate_project(project, docker=docker).results}
    assert found["run.project"].status == status
    assert text in found["run.project"].message
    assert left_behind(docker) == set()


def test_output_is_limited_and_the_client_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner.shutil, "which", lambda _: "/bin/sh")
    done = run_docker(["-c", "printf 0123456789"], 10, 4)
    assert (done.output, done.truncated, done.code) == (b"6789", True, 0)
    done = run_docker(["-c", "sleep 30; echo"], 0.2)
    assert done.timed_out


def test_refused_stop_is_a_timeout_or_a_build_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(pid: int, number: int) -> None:
        raise PermissionError

    monkeypatch.setattr(runner.shutil, "which", lambda _: "/bin/sh")
    monkeypatch.setattr(runner.os, "killpg", refuse)
    # The first argument is only the name that `run_docker` reads; sh runs the second.
    done = run_docker(["-c", "sleep 1"], 0.1)
    assert (done.timed_out, done.code) == (True, -9)
    monkeypatch.setattr(runner.subprocess, "Popen", _Stuck)
    with pytest.raises(DockerFailedError) as caught:
        run_docker(["build", "--tag", "image-name", "."], 0.1)
    assert caught.value.details["image"] == "image-name"


@pytest.mark.parametrize(
    "data",
    [b"<testsuite>", b'<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>', b"", b"\xff\xfe\x00"],
)
def test_bad_xml_gives_none(data: bytes) -> None:
    assert parse_report(data) is None


def test_outcomes_of_a_report() -> None:
    data = b"""<testsuites><testsuite>
        <testcase classname="c" name="a"/><testcase classname="c" name="b"><skipped/></testcase>
        <testcase classname="c" name="d"><failure/></testcase>
        <testcase classname="c" name="e"><error/></testcase></testsuite></testsuites>"""
    assert [outcome for _, outcome in parse_report(data) or []] == [
        "passed",
        "skipped",
        "failed",
        "failed",
    ]
    assert parse_report(XML) == [("c::n", "passed")]


@pytest.mark.parametrize(
    ("runs", "statuses"),
    [
        (lambda: [TestRun(tests=[("a", "passed")])] * 3, ["pass", "pass", "pass"]),
        (
            lambda: [TestRun(tests=[("a", "passed")])] * 2 + [TestRun(tests=[("b", "passed")])],
            ["pass", "fail", "pass"],
        ),
        (lambda: [TestRun(tests=[("a", "passed")], seconds=31)] * 3, ["pass", "pass", "warn"]),
        (lambda: [TestRun(problem="x")] * 3, ["fail", "skip", "pass"]),
    ],
)
def test_judge_runs(runs: Callable[[], list[TestRun]], statuses: list[str]) -> None:
    assert [item.status for item in judge_runs(runs())] == statuses


@pytest.mark.parametrize(
    ("address", "state", "port", "text"),
    [
        ("00000000", "0A", 8000, ""),
        ("0" * 32, "0A", 8000, ""),
        ("0100007F", "0A", 8000, "loopback"),
        ("00000000", "0A", 9000, "preview_port 9000"),
        ("00000000", "01", 8000, "No server"),
    ],
)
def test_listen_rule(address: str, state: str, port: int, text: str) -> None:
    found = _problem(_listeners(TABLE.format(address=address, state=state)), port)
    assert text in found if text else found == ""
