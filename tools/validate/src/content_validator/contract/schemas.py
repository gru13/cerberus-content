"""Intent: Define the data of the project contract."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints
from pydantic_core import PydanticCustomError

from content_validator.contract.patterns import pattern_problem

NAME_REGEX = r"^[a-z0-9]+(-[a-z0-9]+)*$"
# Safe characters only, so the path needs no quotes in a shell command.
WORKDIR_REGEX = r"^(/[A-Za-z0-9._-]+)+$"
ERROR_TYPE = "contract_rule"

# ==================== HELPERS ====================


def _check_pattern(pattern: str) -> str:
    """Refuse a pattern that breaks a pattern rule.

    Functional: Returns the pattern with no change when it is good.
    Technical: Raises a Pydantic error, so the field name goes into the report.
    """
    problem = pattern_problem(pattern)
    if problem:
        raise PydanticCustomError(ERROR_TYPE, "{problem}", {"problem": problem})
    return pattern


def _check_workdir(workdir: str) -> str:
    """Refuse a `.` or `..` part, which the workdir pattern lets through.

    Functional: Returns the path with no change when it is good.
    Technical: Compares each part of the text; it does not look at the disk.
    """
    if {".", ".."} & set(workdir.split("/")):
        raise PydanticCustomError(ERROR_TYPE, "Do not use a . or .. part.")
    return workdir


# ==================== DATA ====================

type Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
type Pattern = Annotated[str, AfterValidator(_check_pattern)]


# :::sch:::in:::
class ProjectConfig(BaseModel):
    """The content of project.yaml."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    name: str = Field(pattern=NAME_REGEX, max_length=50)
    title: Text
    description: Text
    languages: list[Text] = Field(min_length=1)
    tags: list[Text] = []
    editable: list[Pattern] = Field(min_length=1)
    readonly_extra: list[Pattern] = []
    grading_tests: list[Pattern] = []
    test_report: Pattern
    workdir: Annotated[str, AfterValidator(_check_workdir)] = Field(pattern=WORKDIR_REGEX)
    difficulty: int = Field(ge=1, le=5)
    preview_port: int | None = Field(default=None, ge=1024, le=65535)


# :::sch:::
class ReadonlyGroup(BaseModel):
    """One group of files that a learner can never edit."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    name: Text
    reason: Text
    patterns: list[Pattern] = Field(min_length=1)


# :::sch:::
class ReadonlyList(BaseModel):
    """The content of readonly.json."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    groups: list[ReadonlyGroup] = Field(min_length=1)
