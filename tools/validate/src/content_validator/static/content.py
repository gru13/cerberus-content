"""Intent: Search the text of project files for risky content."""

import re
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

from content_validator.contract.errors import FileReadError

# The same key pattern and file names as `.githooks/pre-commit`.
SECRET_REGEX = re.compile(
    r"sk-ant-[A-Za-z0-9_-]{20,}|sk-(proj-)?[A-Za-z0-9_-]{20,}|sk-or-v1-[A-Za-z0-9]{20,}"
    r"|gsk_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{35}|gh[pousr]_[A-Za-z0-9]{30,}"
    r"|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
SECRET_NAMES = ("*.env", ".env.*", "*.pem", "*.key", "*id_rsa*", "*.p12")
LOCALHOST_REGEX = re.compile(r"(localhost|127\.0\.0\.1):\d+")
BROWSER_SUFFIXES = (".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".html")
SCAN_BYTES_MAX = 1024 * 1024

# ==================== HELPERS ====================


def _is_secret_name(path: str) -> bool:
    """Return True when the file name shows a secret file; `*.example` is allowed."""
    name = PurePosixPath(path).name
    return not name.endswith(".example") and any(fnmatchcase(name, p) for p in SECRET_NAMES)


def _matching_lines(root: Path, path: str, regex: re.Pattern[str]) -> list[str]:
    """Return `path:line` for each line that matches.

    Functional: Never returns the text of a line. Skips large files and binary files.
    Technical: A file with a zero byte is binary. Other bad bytes are replaced.
    Limits: Files up to 1 MiB.
    Errors: FileReadError.
    """
    try:
        if (root / path).stat().st_size > SCAN_BYTES_MAX:
            return []
        data = (root / path).read_bytes()
    except OSError as exc:
        raise FileReadError(details={"file": path}) from exc
    if b"\0" in data:
        return []
    lines = data.decode("utf-8", errors="replace").splitlines()
    return [f"{path}:{number}" for number, line in enumerate(lines, 1) if regex.search(line)]


# ==================== CORE ====================


# :::srv:::read:::
def find_secrets(root: Path, files: list[str]) -> list[str]:
    """Return the secret files and the lines that look like a key.

    Functional: Does not open a file that has a secret file name.
    Technical: Checks the name first, then searches the text.
    """
    found: list[str] = []
    for path in files:
        if _is_secret_name(path):
            found.append(f"{path}: the file name shows a secret file")
        else:
            found += _matching_lines(root, path, SECRET_REGEX)
    return found


# :::srv:::read:::
def find_localhost(root: Path, files: list[str]) -> list[str]:
    """Return the lines of browser files that call a port on the local computer.

    Functional: In the browser, localhost is the computer of the learner.
    Technical: Searches only files with a browser suffix; the caller removes locked files.
    """
    found: list[str] = []
    for path in files:
        if path.endswith(BROWSER_SUFFIXES):
            found += _matching_lines(root, path, LOCALHOST_REGEX)
    return found
