"""Intent: Load the files of the project contract."""

import json
from pathlib import Path

import yaml
from pydantic import ValidationError

from content_validator.contract.errors import (
    ConfigInvalidError,
    FileReadError,
    ReadonlyInvalidError,
)
from content_validator.contract.patterns import matches
from content_validator.contract.schemas import ProjectConfig, ReadonlyList

SCHEMA_DIR = Path(__file__).parents[4] / "schema"
FILE_BYTES_MAX = 64 * 1024

# ==================== HELPERS ====================


def read_text_limited(path: Path) -> str:
    """Read a small UTF-8 text file.

    Functional: Reads only a regular file, and never more than the limit.
    Technical: Reads one byte more than the limit to find a file that is too large.
    Limits: 64 KiB.
    Errors: FileReadError (missing, not a file, too large, or not UTF-8).
    """
    details = {"file": path.name}
    if not path.is_file():
        raise FileReadError(details={**details, "reason": "The file does not exist."})
    try:
        with path.open("rb") as stream:
            data = stream.read(FILE_BYTES_MAX + 1)
        if len(data) > FILE_BYTES_MAX:
            raise FileReadError(details={**details, "reason": "The file is larger than 64 KiB."})
        return data.decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        reason = "The file is not readable UTF-8 text."
        raise FileReadError(details={**details, "reason": reason}) from exc


# ==================== CORE ====================


# :::srv:::read:::
def load_config(project_dir: Path) -> ProjectConfig:
    """Load and check project.yaml of one project folder.

    Functional: The name must equal the folder name, without one leading `_`.
    Technical: `yaml.safe_load`, then the Pydantic model. No error holds the file content.
    Errors: FileReadError, ConfigInvalidError.
    """
    text = read_text_limited(project_dir / "project.yaml")
    try:
        config = ProjectConfig.model_validate(yaml.safe_load(text))
    except ValidationError as exc:
        details = {
            ".".join(str(part) for part in error["loc"])[:100] or "file": error["msg"]
            for error in exc.errors()[:20]
        }
        raise ConfigInvalidError(details=details) from exc
    except (yaml.YAMLError, ValueError, RecursionError) as exc:
        # The YAML parser also raises ValueError, for example for a date that does not exist.
        raise ConfigInvalidError(details={"file": "The file is not valid YAML."}) from exc
    folder = project_dir.resolve().name.removeprefix("_")
    if config.name != folder:
        raise ConfigInvalidError(details={"name": f"The name must be equal to '{folder}'."})
    return config


# :::srv:::read:::
def load_readonly(path: Path = SCHEMA_DIR / "readonly.json") -> ReadonlyList:
    """Load the list of files that a learner can never edit.

    Functional: A list with a problem stops the validator; it never becomes an empty list.
    Technical: Pydantic reads and checks the JSON text.
    Errors: FileReadError, ReadonlyInvalidError.
    """
    try:
        return ReadonlyList.model_validate_json(read_text_limited(path))
    except ValidationError as exc:
        raise ReadonlyInvalidError(details={"error_count": exc.error_count()}) from exc


# :::bl:::
def is_locked(path: str, config: ProjectConfig, readonly: ReadonlyList) -> bool:
    """Return True when a read-only rule matches the path.

    Functional: The rules are readonly.json, `readonly_extra`, and `grading_tests`.
    Technical: Joins the patterns of all three sources; O(patterns).
    """
    locked = [pattern for group in readonly.groups for pattern in group.patterns]
    return matches(locked + config.readonly_extra + config.grading_tests, path)


# :::bl:::
# the only edit decision
def is_editable(path: str, config: ProjectConfig, readonly: ReadonlyList) -> bool:
    """Return True when a learner can edit the file at this path.

    Functional: The file matches `editable` and no read-only or grading pattern.
    Technical: Uses `is_locked` for the read-only rules; O(patterns).
    """
    return matches(config.editable, path) and not is_locked(path, config, readonly)


# :::bl:::
def build_schema() -> str:
    """Return the JSON Schema of project.yaml as text.

    Functional: Gives the same text for the same model, so a test can find a stale file.
    Technical: Pydantic makes the schema. It does not hold the pattern and folder rules.
    """
    return json.dumps(ProjectConfig.model_json_schema(), indent=2) + "\n"


# `python -m content_validator.contract.service` writes the schema file again.
if __name__ == "__main__":
    (SCHEMA_DIR / "project.schema.json").write_text(build_schema(), encoding="utf-8")
