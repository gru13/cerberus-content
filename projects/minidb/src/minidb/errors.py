"""Intent: Define the base error of minidb."""

from typing import ClassVar


class MiniDbError(Exception):
    """The base of all minidb errors: a fixed code, a fixed message, and variable details."""

    code: ClassVar[str] = "minidb.error"
    message: ClassVar[str] = "The database has an error."

    def __init__(self, *, details: dict[str, int | str] | None = None) -> None:
        """Keep a copy of the details; no details gives an empty dictionary."""
        super().__init__(self.message)
        self.details = dict(details or {})

    def __str__(self) -> str:
        """Show the message, then the details.

        Functional: Gives "message (name=value, ...)", or only the message without details.
        Technical: Joins the details in the order that the caller gave them.
        """
        if not self.details:
            return self.message
        shown = ", ".join(f"{name}={value}" for name, value in self.details.items())
        return f"{self.message} ({shown})"
