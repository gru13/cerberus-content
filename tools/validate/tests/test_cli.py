"""Intent: Test the command with its output."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from content_validator.cli import app
from content_validator.report import CheckResult, Report, render


# :::tst:::unit:::
def test_static_only_passes(project: Path) -> None:
    done = CliRunner().invoke(app, [str(project), "--static-only"])
    assert done.exit_code == 0
    assert done.stdout.rstrip().endswith("PASS")
    assert "skip  build.image" in done.stdout
    logs = [json.loads(line) for line in done.stderr.splitlines()]
    assert logs[-1]["event"] == "project.validate.pass"
    assert logs[0]["event"] == "project.check.pass"
    assert logs[0]["object"] == {"type": "Project", "id": "demo"}
    assert len({entry["trace_id"] for entry in logs}) == 1


def test_failed_check_exits_1_and_skips_docker(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", "")
    (project / "README.md").unlink()
    done = CliRunner().invoke(app, [str(project)])
    assert done.exit_code == 1
    assert done.stdout.rstrip().endswith("FAIL")


def test_missing_docker_exits_2_and_never_passes(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", "")
    done = CliRunner().invoke(app, [str(project)])
    assert done.exit_code == 2
    assert "PASS" not in done.stdout
    assert json.loads(done.stderr.splitlines()[-1])["event"] == "project.validate.error"


def test_stopped_daemon_exits_2(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOCKER_HOST", "unix:///nothing/here.sock")
    monkeypatch.delenv("DOCKER_CONTEXT", raising=False)
    done = CliRunner().invoke(app, [str(project)])
    assert done.exit_code == 2
    assert "PASS" not in done.stdout


@pytest.mark.parametrize("args", [["/nothing/here"], [], ["--unknown"]])
def test_bad_use_exits_2(args: list[str]) -> None:
    assert CliRunner().invoke(app, args).exit_code == 2


def test_report_text_cannot_add_lines_or_terminal_codes() -> None:
    item = CheckResult(
        check="a.b",
        status="fail",
        message="Bad.",
        details=["x\n::error::y\x1b[2J"] + ["d"] * 30,
        output="::set-output\nsecond",
    )
    text = render(Report(project="p", results=[item]))
    assert not any(line.startswith("::") for line in text.split("\n"))
    assert "\x1b" not in text
    assert "and 11 more" in text
    assert "| second" in text


def test_output_and_details_never_go_into_the_log(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    item = CheckResult(
        check="a.b", status="fail", message="Bad.", details=["d-text"], output="o-text"
    )
    report = Report(project="p", results=[item])
    monkeypatch.setattr("content_validator.cli.validate_project", lambda *a, **k: report)
    done = CliRunner().invoke(app, [str(project)])
    assert "o-text" in done.stdout
    assert "o-text" not in done.stderr
    assert "d-text" not in done.stderr
