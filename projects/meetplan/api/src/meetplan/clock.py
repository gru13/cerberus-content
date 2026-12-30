"""Intent: Tell the current time."""

from datetime import UTC, datetime


# :::inf:::
class Clock:
    """The clock of the computer. Tests give the app a different one."""

    def now(self) -> datetime:
        """Give the current time in UTC, in whole seconds."""
        return datetime.now(UTC).replace(microsecond=0)
