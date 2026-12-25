"""Intent: Test the task scripts by running them with sh."""

import subprocess
from pathlib import Path

from content_validator.tasks.schemas import TaskFile
from content_validator.tasks.service import script_for


# :::tst:::hlp:::
def run(tmp_path: Path, *tasks: dict[str, object], label: str = "run-tests") -> tuple[int, str]:
    required = [{"label": "run-project", "command": "true"}]
    if not any(task["label"] == "run-tests" for task in tasks):
        required.append({"label": "run-tests", "command": "true"})
    file = TaskFile.model_validate({"version": "2.0.0", "tasks": [*tasks, *required]})
    script = script_for(file, label, str(tmp_path))
    done = subprocess.run(  # noqa: S603
        ["/bin/sh", "-c", script], cwd="/", capture_output=True, text=True, timeout=10, check=False
    )
    return done.returncode, done.stdout


def task(label: str, command: str, **keys: object) -> dict[str, object]:
    return {"label": label, "command": command, **keys}


def group(order: str, *parts: str, label: str = "run-tests") -> dict[str, object]:
    return {"label": label, "dependsOn": list(parts), "dependsOrder": order}


# :::tst:::unit:::
def test_command_runs_in_workdir_and_cwd(tmp_path: Path) -> None:
    folder = tmp_path / "a b"
    folder.mkdir()
    assert run(tmp_path, task("run-tests", "pwd")) == (0, f"{tmp_path}\n")
    for cwd in ["a b", "${workspaceFolder}/a b", str(folder)]:
        assert run(tmp_path, task("run-tests", "pwd", options={"cwd": cwd})) == (0, f"{folder}\n")


def test_missing_cwd_stops_the_command(tmp_path: Path) -> None:
    code, out = run(tmp_path, task("run-tests", "echo no; echo no", options={"cwd": "gone"}))
    assert (code, out) == (1, "")


def test_shell_args_are_quoted(tmp_path: Path) -> None:
    words = ["a b", "$HOME", "it's", "; echo bad", "${workspaceFolder}/x"]
    code, out = run(tmp_path, task("run-tests", "printf '%s\\n'", args=words))
    assert code == 0
    assert out.splitlines() == ["a b", "$HOME", "it's", "; echo bad", f"{tmp_path}/x"]


def test_shell_command_goes_in_as_it_is(tmp_path: Path) -> None:
    code, out = run(tmp_path, task("run-tests", "X=1; echo $X # a comment"))
    assert (code, out) == (0, "1\n")


def test_process_command_is_quoted(tmp_path: Path) -> None:
    tool = tmp_path / "my tool"
    tool.write_text('#!/bin/sh\necho "$1"\n', encoding="utf-8")
    tool.chmod(0o755)
    command = "${workspaceFolder}/my tool"
    code, out = run(tmp_path, task("run-tests", command, type="process", args=["$HOME"]))
    assert (code, out) == (0, "$HOME\n")


def test_sequence_stops_at_a_failure(tmp_path: Path) -> None:
    tasks = [task("a", "echo a"), task("b", "exit 3"), task("c", "echo c")]
    code, out = run(tmp_path, group("sequence", "a", "b", "c"), *tasks)
    assert (code, out) == (3, "a\n")


def test_parallel_waits_for_all_and_fails(tmp_path: Path) -> None:
    slow = task("slow", "sleep 0.3; echo done > slow.txt")
    code, _ = run(tmp_path, group("parallel", "bad", "slow"), task("bad", "exit 3"), slow)
    assert code == 1
    assert (tmp_path / "slow.txt").exists()


def test_parallel_parts_run_at_the_same_time(tmp_path: Path) -> None:
    # Each part waits for the file of the other, so a sequence never ends.
    first = task("a", "touch a; while [ ! -e b ]; do sleep 0.05; done")
    second = task("b", "touch b; while [ ! -e a ]; do sleep 0.05; done")
    code, _ = run(tmp_path, group("parallel", "a", "b"), first, second)
    assert code == 0


def test_nested_parallel_failure_reaches_the_top(tmp_path: Path) -> None:
    inner = group("parallel", "bad", "ok", label="inner")
    after = task("after", "echo after")
    tasks = [inner, task("bad", "false"), task("ok", "true"), after]
    code, out = run(tmp_path, group("sequence", "inner", "after"), *tasks)
    assert (code, out) == (1, "")
    code, out = run(tmp_path, group("parallel", "inner", "after"), *tasks)
    assert (code, out) == (1, "after\n")


def test_parallel_that_passes_gives_zero(tmp_path: Path) -> None:
    tasks = [task("a", "true"), task("b", "true")]
    assert run(tmp_path, group("parallel", "a", "b"), *tasks)[0] == 0
