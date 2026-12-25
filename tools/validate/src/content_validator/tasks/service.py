"""Intent: Turn the tasks file into shell scripts."""

import json
import shlex
from graphlib import TopologicalSorter
from pathlib import Path, PurePosixPath

from pydantic import ValidationError

from content_validator.contract.service import read_text_limited
from content_validator.tasks.errors import TaskInvalidError
from content_validator.tasks.schemas import WORKDIR_VARIABLE, Task, TaskFile

# ==================== HELPERS ====================


def _error_details(error: ValidationError, data: object) -> dict[str, str]:
    """Name the task and the key of each validation error.

    Functional: Gives entries such as `task build: command` with the reason.
    Technical: Reads the label from the raw data, because the model does not exist.
    Limits: The first 20 errors; names are cut at 100 characters.
    """
    details: dict[str, str] = {}
    for item in error.errors()[:20]:
        location = item["loc"]
        name = ".".join(str(part) for part in location) or "file"
        if len(location) > 1 and location[0] == "tasks" and isinstance(data, dict):
            task = data["tasks"][location[1]]
            label = task.get("label") if isinstance(task, dict) else None
            key = location[2] if len(location) > 2 else "task"
            name = f"task {label or location[1]}: {key}"
        details[name[:100]] = item["msg"]
    return details


def _command_script(task: Task, workdir: str) -> str:
    """Make the subshell that runs the command of one task.

    Functional: Runs in the cwd of the task; a `cd` failure stops the command.
    Technical: A shell command goes in as it is; `shlex.quote` protects all other words.
    Why: The newlines keep a `;` or a `#` in the command inside the subshell.
    """
    command = (task.command or "").replace(WORKDIR_VARIABLE, workdir)
    words = [shlex.quote(command) if task.type == "process" else command]
    words += [shlex.quote(arg.replace(WORKDIR_VARIABLE, workdir)) for arg in task.args]
    cwd = (task.options.cwd if task.options else None) or workdir
    cwd = str(PurePosixPath(workdir) / cwd.replace(WORKDIR_VARIABLE, workdir))
    return f"(\ncd {shlex.quote(cwd)} || exit 1\n{' '.join(words)}\n)"


def _compound_script(task: Task, parts: list[str]) -> str:
    """Make the subshell that runs the dependencies of one task.

    Functional: A sequence stops at a failure. Parallel parts all finish; one failure fails all.
    Technical: Sequence joins with `&&`. Parallel starts jobs, then waits for each process id.
    """
    if task.depends_order == "sequence":
        return "(\n" + " && ".join(parts) + "\n)"
    starts = "".join(f'{part} &\npids="$pids $!"\n' for part in parts)
    waits = 'status=0\nfor pid in $pids; do wait "$pid" || status=1; done\nexit "$status"'
    return f'(\npids=""\n{starts}{waits}\n)'


# ==================== CORE ====================


# :::srv:::read:::
def load_tasks(project_dir: Path) -> TaskFile:
    """Load and check .vscode/tasks.json of one project folder.

    Functional: Accepts plain JSON with the supported keys only.
    Technical: `json.loads`, then the Pydantic model.
    Errors: FileReadError, TaskInvalidError.
    """
    text = read_text_limited(project_dir / ".vscode" / "tasks.json")
    try:
        data = json.loads(text)
        return TaskFile.model_validate(data)
    except ValidationError as exc:
        raise TaskInvalidError(details=_error_details(exc, data)) from exc
    except (ValueError, RecursionError) as exc:
        reason = "The file is not plain JSON. Do not use comments."
        raise TaskInvalidError(details={"file": reason}) from exc


# :::bl:::
def script_for(tasks: TaskFile, label: str, workdir: str) -> str:
    """Make the POSIX sh script that runs one task and its dependencies.

    Functional: The exit status of the script is the result of the task.
    Technical: Builds each script after its dependencies, so it needs no recursion.
    Errors: TaskInvalidError (unknown label).
    """
    by_label = {task.label: task for task in tasks.tasks}
    if label not in by_label:
        raise TaskInvalidError(details={f"task {label}": "The task does not exist."})
    scripts: dict[str, str] = {}
    order = TopologicalSorter({task.label: task.dependencies for task in tasks.tasks})
    for name in order.static_order():
        task = by_label[name]
        if task.command is None:
            script = _compound_script(task, [scripts[part] for part in task.dependencies])
        else:
            script = _command_script(task, workdir)
        scripts[name] = script
    return scripts[label] + "\n"
