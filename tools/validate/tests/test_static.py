"""Intent: Test the static checks."""

import os
from pathlib import Path

import pytest

from content_validator.contract.errors import FileReadError
from content_validator.report import CheckResult
from content_validator.static.service import run_static

KEY = "sk-ant-" + "a" * 30
CONFIG = """name: demo
title: Demo
description: Demo.
languages: [python]
difficulty: 1
editable: [src/]
workdir: /workspace
test_report: reports/*.xml
"""


# :::tst:::hlp:::
def checks(project: Path) -> dict[str, CheckResult]:
    return {item.check: item for item in run_static(project).results}


def write(project: Path, path: str, text: str) -> None:
    (project / path).parent.mkdir(parents=True, exist_ok=True)
    (project / path).write_text(text, encoding="utf-8")


# :::tst:::unit:::
def test_good_project_has_no_problem(project: Path) -> None:
    assert {item.status for item in checks(project).values()} == {"pass"}


@pytest.mark.parametrize("path", ["Dockerfile", "README.md", ".vscode/tasks.json"])
def test_missing_file_fails(project: Path, path: str) -> None:
    (project / path).unlink()
    assert checks(project)["files.required"].details == [path]


def test_bad_config_skips_only_the_checks_that_need_it(project: Path) -> None:
    write(project, "project.yaml", CONFIG.replace("difficulty: 1", "difficulty: 9"))
    write(project, "notes.txt", KEY)
    found = checks(project)
    assert found["config.valid"].status == "fail"
    assert found["editable.files"].status == "skip"
    assert found["tasks.valid"].status == "pass"
    assert found["secrets.found"].status == "fail"


@pytest.mark.parametrize("path", ["link.txt", "src/greeter/link.py", "node_modules"])
def test_symlink_fails(project: Path, path: str) -> None:
    (project / path).parent.mkdir(exist_ok=True)
    os.symlink("/etc", project / path)
    assert checks(project)["files.links"].details == [path]


def test_linked_config_is_not_read(project: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.write_text("private: value", encoding="utf-8")
    (project / "project.yaml").unlink()
    (project / "project.yaml").symlink_to(outside)
    found = checks(project)["config.valid"]
    assert (found.status, found.details) == ("skip", [])


@pytest.mark.parametrize(
    ("changes", "check", "status"),
    [
        ("editable: [nothing/]", "editable.files", "fail"),
        ("editable: [tests/]", "editable.files", "fail"),
        ("editable: [src/, gone.py]", "editable.patterns", "warn"),
        ("editable: [src/]\ngrading_tests: [gone.py]", "grading.patterns", "fail"),
    ],
)
def test_pattern_problems(project: Path, changes: str, check: str, status: str) -> None:
    write(project, "project.yaml", CONFIG.replace("editable: [src/]", changes))
    assert checks(project)[check].status == status


def test_old_report_fails(project: Path) -> None:
    write(project, "reports/junit.xml", "<testsuite/>")
    assert checks(project)["report.stale"].details == ["reports/junit.xml"]


@pytest.mark.parametrize("path", [".env", "a/prod.env", "id_rsa", "server.key"])
def test_secret_file_name_fails_without_its_content(project: Path, path: str) -> None:
    write(project, path, "PASSWORD=do-not-show")
    found = checks(project)["secrets.found"]
    assert found.status == "fail"
    assert "do-not-show" not in found.model_dump_json()


def test_example_env_file_passes(project: Path) -> None:
    write(project, ".env.example", "KEY=")
    assert checks(project)["secrets.found"].status == "pass"


def test_secret_gives_file_and_line_never_the_value(project: Path) -> None:
    write(project, "src/config.py", f"x = 1\nkey = '{KEY}'\n")
    found = checks(project)["secrets.found"]
    assert found.details == ["src/config.py:2"]
    assert KEY not in found.model_dump_json()


@pytest.mark.parametrize("data", [b"\0" + KEY.encode(), b" " * (1024 * 1024) + KEY.encode()])
def test_binary_and_large_files_are_not_read(project: Path, data: bytes) -> None:
    (project / "blob").write_bytes(data)
    assert checks(project)["secrets.found"].status == "pass"


@pytest.mark.parametrize(
    ("path", "status"),
    [("src/app.ts", "warn"), ("src/app.py", "pass"), ("src/app.test.ts", "pass")],
)
def test_localhost_warns_only_in_browser_code(project: Path, path: str, status: str) -> None:
    write(project, path, "fetch('http://localhost:3000/api')")
    assert checks(project)["urls.localhost"].status == status


def test_skipped_folders_are_not_checked(project: Path) -> None:
    write(project, "node_modules/a/.env", "A=1")
    assert checks(project)["secrets.found"].status == "pass"


def test_unreadable_folder_stops_the_validator(project: Path) -> None:
    (project / "src").chmod(0)
    try:
        if os.access(project / "src", os.R_OK):
            pytest.skip("This file system or user ignores the mode.")
        with pytest.raises(FileReadError):
            run_static(project)
    finally:
        (project / "src").chmod(0o755)
