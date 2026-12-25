"""Intent: Test the files of the project contract."""

from pathlib import Path

import pytest
import yaml

from content_validator.contract.errors import (
    ConfigInvalidError,
    FileReadError,
    ReadonlyInvalidError,
)
from content_validator.contract.service import (
    SCHEMA_DIR,
    build_schema,
    load_config,
    load_readonly,
)

GOOD = {
    "name": "shop-cart",
    "title": "Shop cart",
    "description": "A small cart.",
    "languages": ["python"],
    "editable": ["src/"],
    "test_report": "reports/*.xml",
    "workdir": "/workspace",
    "difficulty": 2,
}


# :::tst:::hlp:::
def write_project(tmp_path: Path, text: str, folder: str = "shop-cart") -> Path:
    project = tmp_path / folder
    project.mkdir()
    (project / "project.yaml").write_text(text, encoding="utf-8")
    return project


# :::tst:::unit:::
@pytest.mark.parametrize("folder", ["shop-cart", "_shop-cart"])
def test_good_config_loads(tmp_path: Path, folder: str) -> None:
    config = load_config(write_project(tmp_path, yaml.safe_dump(GOOD), folder))
    assert config.name == "shop-cart"
    assert config.tags == []
    assert config.preview_port is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "Shop_Cart"),
        ("name", "a" * 51),
        ("title", "   "),
        ("languages", []),
        ("editable", []),
        ("editable", ["!src/"]),
        ("readonly_extra", ["../x"]),
        ("grading_tests", ["a\\b"]),
        ("grading_tests", ["[z-a]"]),
        ("test_report", "#x"),
        ("workdir", "/"),
        ("workdir", "workspace"),
        ("workdir", "/a/../b"),
        ("workdir", "/."),
        ("workdir", "/a b"),
        ("workdir", "/a$b"),
        ("workdir", "/a/"),
        ("difficulty", 6),
        ("difficulty", "2"),
        ("preview_port", 80),
        ("surprise", 1),
    ],
)
def test_bad_field_is_named(tmp_path: Path, field: str, value: object) -> None:
    project = write_project(tmp_path, yaml.safe_dump({**GOOD, field: value}))
    with pytest.raises(ConfigInvalidError) as caught:
        load_config(project)
    assert any(key.split(".")[0] == field for key in caught.value.details)


def test_missing_field_is_named(tmp_path: Path) -> None:
    data = {key: value for key, value in GOOD.items() if key != "workdir"}
    with pytest.raises(ConfigInvalidError) as caught:
        load_config(write_project(tmp_path, yaml.safe_dump(data)))
    assert list(caught.value.details) == ["workdir"]


def test_name_must_equal_folder(tmp_path: Path) -> None:
    with pytest.raises(ConfigInvalidError) as caught:
        load_config(write_project(tmp_path, yaml.safe_dump(GOOD), "other"))
    assert list(caught.value.details) == ["name"]


@pytest.mark.parametrize(
    "text",
    ["a: [secret-value", "!!python/object:os.system {}", "when: 2024-99-99", "[" * 3000, "- a", ""],
)
def test_bad_yaml_does_not_show_the_file(tmp_path: Path, text: str) -> None:
    with pytest.raises(ConfigInvalidError) as caught:
        load_config(write_project(tmp_path, text))
    assert "secret-value" not in caught.value.to_text()


@pytest.mark.parametrize("data", [b"a" * (64 * 1024 + 1), b"\xff\xfe\x00"])
def test_unreadable_file_fails(tmp_path: Path, data: bytes) -> None:
    project = write_project(tmp_path, "")
    (project / "project.yaml").write_bytes(data)
    with pytest.raises(FileReadError):
        load_config(project)


def test_missing_file_fails(tmp_path: Path) -> None:
    with pytest.raises(FileReadError):
        load_config(tmp_path)


@pytest.mark.parametrize("text", ['{"groups": []}', "{", '{"groups": [{"name": "a"}]}'])
def test_bad_readonly_list_fails(tmp_path: Path, text: str) -> None:
    path = tmp_path / "readonly.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ReadonlyInvalidError):
        load_readonly(path)


def test_schema_file_is_current() -> None:
    stored = (SCHEMA_DIR / "project.schema.json").read_text(encoding="utf-8")
    assert stored == build_schema(), "Run: python -m content_validator.contract.service"
