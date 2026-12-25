"""Intent: Test which files a learner can edit."""

import pytest

from content_validator.contract.patterns import matches, pattern_problem
from content_validator.contract.schemas import ProjectConfig
from content_validator.contract.service import is_editable, load_readonly

CONFIG = ProjectConfig(
    name="demo",
    title="Demo",
    description="Demo.",
    languages=["python"],
    editable=["**"],
    readonly_extra=["src/vendor/"],
    grading_tests=["checks/secret.py"],
    test_report="reports/*.xml",
    workdir="/workspace",
    difficulty=1,
)


# :::tst:::unit:::
@pytest.mark.parametrize("pattern", ["", "  ", "!a", "#a", "a\\b", "..", "a/../b", "[z-a]"])
def test_bad_pattern_has_a_reason(pattern: str) -> None:
    assert pattern_problem(pattern)


@pytest.mark.parametrize("pattern", ["src/", "*.py", "/a/**/b", "a..b"])
def test_good_pattern_passes(pattern: str) -> None:
    assert pattern_problem(pattern) is None


def test_patterns_follow_gitignore_rules() -> None:
    assert matches(["/src/"], "src/a/b.py")
    assert not matches(["/src/"], "app/src/b.py")
    assert not matches([], "src/a.py")


@pytest.mark.parametrize(
    "path",
    [
        "tests/test_a.py",
        "app/__tests__/a.js",
        "app/test/a.js",
        "test_a.py",
        "a_test.py",
        "conftest.py",
        "src/a.test.ts",
        "src/a.spec.ts",
        "pyproject.toml",
        "requirements-dev.txt",
        "web/package.json",
        "tsconfig.app.json",
        "vite.config.ts",
        "uv.lock",
        "package-lock.json",
        "Dockerfile",
        ".dockerignore",
        ".vscode/tasks.json",
        "project.yaml",
        "README.md",
        "src/vendor/lib.py",
        "checks/secret.py",
    ],
)
def test_locked_file_is_not_editable(path: str) -> None:
    assert not is_editable(path, CONFIG, load_readonly())


def test_source_file_is_editable() -> None:
    assert is_editable("src/cart.py", CONFIG, load_readonly())


def test_file_outside_editable_is_not_editable() -> None:
    config = CONFIG.model_copy(update={"editable": ["src/"]})
    assert not is_editable("other/cart.py", config, load_readonly())
