"""Intent: Test the load of tasks.json."""

import json
from pathlib import Path

import pytest

from content_validator.contract.errors import FileReadError
from content_validator.tasks.errors import TaskInvalidError
from content_validator.tasks.service import load_tasks, script_for

RUN = {"label": "run-project", "command": "true"}
TEST = {"label": "run-tests", "command": "pytest"}


# :::tst:::hlp:::
def write_tasks(tmp_path: Path, text: str) -> Path:
    (tmp_path / ".vscode").mkdir(exist_ok=True)
    (tmp_path / ".vscode" / "tasks.json").write_text(text, encoding="utf-8")
    return tmp_path


def load(tmp_path: Path, *tasks: object) -> Path:
    return write_tasks(tmp_path, json.dumps({"version": "2.0.0", "tasks": list(tasks)}))


# :::tst:::unit:::
def test_editor_keys_are_allowed(tmp_path: Path) -> None:
    extra = {
        "detail": "d",
        "group": {"kind": "test"},
        "presentation": {},
        "problemMatcher": [],
        "isBackground": True,
    }
    tasks = load_tasks(load(tmp_path, {**RUN, **extra}, TEST))
    assert [task.label for task in tasks.tasks] == ["run-project", "run-tests"]


@pytest.mark.parametrize(
    ("task", "name"),
    [
        ({"label": "a", "command": "x", "env": {}}, "task a: env"),
        ({"label": "a", "command": "x", "options": {"env": {}}}, "task a: options"),
        ({"label": "a", "command": "x", "type": "npm"}, "task a: type"),
        ({"label": "a", "command": {"value": "x"}}, "task a: command"),
        ({"label": "a", "dependsOn": [1]}, "task a: dependsOn"),
        ({"label": "a"}, "task a: task"),
        ({"command": "x"}, "task 2: label"),
    ],
)
def test_bad_key_names_task_and_key(tmp_path: Path, task: dict[str, object], name: str) -> None:
    with pytest.raises(TaskInvalidError) as caught:
        load_tasks(load(tmp_path, RUN, TEST, task))
    assert name in caught.value.details


@pytest.mark.parametrize(
    ("task", "text"),
    [
        ({"label": "a", "command": "x", "dependsOn": "run-tests"}, "command and dependsOn"),
        ({"label": "a", "dependsOn": []}, "command and dependsOn"),
        ({"label": "a", "dependsOn": "run-tests", "args": ["x"]}, "args and options"),
        ({"label": "a", "command": "x", "dependsOrder": "sequence"}, "dependsOrder"),
        ({"label": "a", "command": "echo ${file}"}, "variable"),
        ({"label": "a", "command": "x", "args": ["${env:HOME}"]}, "variable"),
        ({"label": "a", "command": "x", "options": {"cwd": "${HOME}"}}, "variable"),
        ({"label": "run-tests", "command": "x"}, "Two tasks"),
        ({"label": "cerberus-a", "command": "x"}, "reserved"),
        ({"label": "a", "dependsOn": "nothing"}, "unknown label"),
        ({"label": "a", "dependsOn": "a"}, "cycle"),
    ],
)
def test_bad_task_gives_a_clear_reason(tmp_path: Path, task: dict[str, object], text: str) -> None:
    with pytest.raises(TaskInvalidError) as caught:
        load_tasks(load(tmp_path, RUN, TEST, task))
    assert text in caught.value.to_text()


def test_long_cycle_fails(tmp_path: Path) -> None:
    first = {"label": "a", "dependsOn": "b"}
    second = {"label": "b", "dependsOn": "a"}
    with pytest.raises(TaskInvalidError, match="not valid") as caught:
        load_tasks(load(tmp_path, RUN, TEST, first, second))
    assert "cycle" in caught.value.to_text()


@pytest.mark.parametrize("present", [RUN, TEST])
def test_required_label_is_exact(tmp_path: Path, present: dict[str, str]) -> None:
    other = {"label": "Run-Tests", "command": "x"}
    with pytest.raises(TaskInvalidError) as caught:
        load_tasks(load(tmp_path, present, other))
    assert "missing" in caught.value.to_text()


@pytest.mark.parametrize(
    "text",
    [
        '// comment\n{"version": "2.0.0", "tasks": []}',
        "[" * 30000,
        "[]",
        '{"version": "2.0.0", "tasks": [1]}',
        '{"version": "0.1.0", "tasks": []}',
        '{"version": "2.0.0", "tasks": [], "inputs": []}',
    ],
)
def test_bad_file_fails(tmp_path: Path, text: str) -> None:
    with pytest.raises(TaskInvalidError):
        load_tasks(write_tasks(tmp_path, text))


def test_too_many_tasks_fail(tmp_path: Path) -> None:
    many = [{"label": f"t{n}", "command": "x"} for n in range(49)]
    with pytest.raises(TaskInvalidError):
        load_tasks(load(tmp_path, RUN, TEST, *many))


def test_missing_file_fails(tmp_path: Path) -> None:
    with pytest.raises(FileReadError):
        load_tasks(tmp_path)


def test_unknown_label_has_no_script(tmp_path: Path) -> None:
    with pytest.raises(TaskInvalidError):
        script_for(load_tasks(load(tmp_path, RUN, TEST)), "nothing", "/workspace")


@pytest.mark.parametrize("parts", [(["b", "b"], []), (["b"], ["b"])])
def test_shared_dependency_fails(tmp_path: Path, parts: tuple[list[str], list[str]]) -> None:
    tasks = [{"label": f"a{n}", "dependsOn": part} for n, part in enumerate(parts) if part]
    with pytest.raises(TaskInvalidError) as caught:
        load_tasks(load(tmp_path, RUN, TEST, {"label": "b", "command": "x"}, *tasks))
    assert "more than one" in caught.value.to_text()
