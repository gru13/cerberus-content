"""Intent: Define the supported part of the VS Code tasks file."""

from graphlib import CycleError, TopologicalSorter
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_core import PydanticCustomError

WORKDIR_VARIABLE = "${workspaceFolder}"
REQUIRED_LABELS = ("run-project", "run-tests")
RESERVED_PREFIX = "cerberus-"
TASKS_MAX = 50
ERROR_TYPE = "task_rule"

# ==================== DATA ====================


# :::sch:::in:::
class TaskOptions(BaseModel):
    """The supported options of one task."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    cwd: str | None = Field(default=None, min_length=1)


# :::sch:::in:::
class Task(BaseModel):
    """One task: it runs a command, or it runs other tasks."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    label: str = Field(min_length=1)
    type: Literal["shell", "process"] = "shell"
    command: str | None = Field(default=None, min_length=1)
    args: list[str] = []
    depends_on: str | list[str] | None = Field(default=None, alias="dependsOn")
    depends_order: Literal["parallel", "sequence"] = Field(default="parallel", alias="dependsOrder")
    options: TaskOptions | None = None
    # Only the editor reads these keys, so any value is correct.
    detail: object = None
    group: object = None
    presentation: object = None
    problem_matcher: object = Field(default=None, alias="problemMatcher")
    is_background: object = Field(default=None, alias="isBackground")

    @property
    def dependencies(self) -> list[str]:
        """Return the labels in `dependsOn` as a list."""
        if isinstance(self.depends_on, str):
            return [self.depends_on]
        return list(self.depends_on or [])

    @model_validator(mode="after")
    def check_shape(self) -> Self:
        """Check that the keys of the task agree with each other.

        Functional: A task has `command` or `dependsOn`, and no key that has no effect.
        Technical: Also refuses every `${...}` variable except the workspace folder.
        """
        if (self.command is None) == (not self.dependencies):
            raise PydanticCustomError(ERROR_TYPE, "Use one of the keys command and dependsOn.")
        if self.command is None and (self.args or self.options):
            raise PydanticCustomError(ERROR_TYPE, "The keys args and options need the key command.")
        if self.command is not None and "depends_order" in self.model_fields_set:
            raise PydanticCustomError(ERROR_TYPE, "The key dependsOrder needs the key dependsOn.")
        cwd = self.options.cwd if self.options else None
        for key, value in [
            ("command", self.command),
            ("cwd", cwd),
            *(("args", a) for a in self.args),
        ]:
            if value and "${" in value.replace(WORKDIR_VARIABLE, ""):
                message = "The key {key} has an unknown variable. Write $VAR for a shell variable."
                raise PydanticCustomError(ERROR_TYPE, message, {"key": key})
        return self


# :::sch:::in:::
class TaskFile(BaseModel):
    """The content of .vscode/tasks.json."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    version: Literal["2.0.0"]
    tasks: list[Task] = Field(max_length=TASKS_MAX)

    @model_validator(mode="after")
    def check_labels(self) -> Self:
        """Check the rules that involve more than one task.

        Functional: Labels are unique, required ones exist, no task is a dependency two times,
            and dependencies have no cycle.
        Technical: `graphlib` finds a cycle without recursion; O(tasks + dependencies).
        """
        labels = [task.label for task in self.tasks]
        for label in labels:
            if labels.count(label) > 1:
                raise PydanticCustomError(ERROR_TYPE, "Two tasks have the label {l}.", {"l": label})
            if label.startswith(RESERVED_PREFIX):
                message = "The label {l} is reserved. Do not start a label with cerberus-."
                raise PydanticCustomError(ERROR_TYPE, message, {"l": label})
        for label in REQUIRED_LABELS:
            if label not in labels:
                raise PydanticCustomError(ERROR_TYPE, "The task {l} is missing.", {"l": label})
        for task in self.tasks:
            if not set(task.dependencies) <= set(labels):
                message = "The task {l} has an unknown label in dependsOn."
                raise PydanticCustomError(ERROR_TYPE, message, {"l": task.label})
        used = [name for task in self.tasks for name in task.dependencies]
        for name in used:
            if used.count(name) > 1:
                message = "The task {l} is in more than one dependsOn entry."
                raise PydanticCustomError(ERROR_TYPE, message, {"l": name})
        try:
            TopologicalSorter({task.label: task.dependencies for task in self.tasks}).prepare()
        except CycleError as exc:
            raise PydanticCustomError(ERROR_TYPE, "The key dependsOn makes a cycle.") from exc
        return self
