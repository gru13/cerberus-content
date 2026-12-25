"""Intent: Define the errors of the tasks module."""

from typing import ClassVar

from content_validator.errors import ValidatorError


class TaskInvalidError(ValidatorError):
    """tasks.json breaks a rule; the details name the task and the key."""

    code: ClassVar[str] = "tasks.file.invalid"
    message: ClassVar[str] = "The file tasks.json is not valid."
