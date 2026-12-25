"""Intent: Decide which project paths a pattern list matches."""

import re
from collections.abc import Sequence

from pathspec import GitIgnoreSpec

# ==================== CORE ====================


# :::bl:::
def pattern_problem(pattern: str) -> str | None:
    """Return why a pattern is not allowed, or None for a good pattern.

    Functional: Refuses empty patterns, `!`, `#`, backslashes, `..` parts, and bad syntax.
    Technical: Checks the text, then compiles it with the gitignore rules of pathspec.
    """
    if not pattern.strip():
        return "The pattern is empty."
    if pattern.startswith(("!", "#")):
        return "A pattern must not start with ! or #."
    if "\\" in pattern:
        return "A pattern must not contain a backslash."
    if ".." in pattern.split("/"):
        return "A pattern must not contain a .. part."
    try:
        GitIgnoreSpec.from_lines([pattern])
    except ValueError, re.error:
        return "The pattern does not have valid gitignore syntax."
    return None


# :::bl:::
def matches(patterns: Sequence[str], path: str) -> bool:
    """Return True when one of the patterns matches the path.

    Functional: `path` is relative to the project root and uses `/`.
    Technical: Uses the `.gitignore` rules of pathspec; O(patterns).
    """
    return GitIgnoreSpec.from_lines(patterns).match_file(path)
