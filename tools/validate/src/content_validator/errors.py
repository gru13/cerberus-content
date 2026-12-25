"""Intent: Define the base of every validator error."""

from collections.abc import Mapping
from typing import ClassVar

type DetailValue = str | int | float | bool | None


class ValidatorError(Exception):
    """Base class for every error that validator code raises.

    Functional: Subclasses name one failure; callers catch by class and read `code`.
    Technical: `code` and `message` are class constants; variable data goes in `details`.
    Invariants: `message` is one STE100 sentence; details hold no secrets and no file content.
    """

    code: ClassVar[str] = "validator.error"
    message: ClassVar[str] = "An error occurs in the validator."

    def __init__(self, *, details: Mapping[str, DetailValue] | None = None) -> None:
        """Create the error with optional safe details.

        Functional: Stores context values that help a person see what failed.
        Technical: Copies `details` so later changes by the caller do not alter the error.
        """
        super().__init__(self.message)
        self.details: dict[str, DetailValue] = dict(details or {})

    def to_text(self) -> str:
        """Return the error as plain text for a terminal.

        Functional: Gives the message and code on one line, then one line for each detail.
        Technical: Formats the fixed message and the safe details; O(details).
        """
        lines = [f"{self.message} ({self.code})"]
        lines += [f"  {name}: {value}" for name, value in self.details.items()]
        return "\n".join(lines)


class UsageError(ValidatorError):
    """The command has an argument that the validator cannot use."""

    code: ClassVar[str] = "validator.usage"
    message: ClassVar[str] = "The command is not correct."
