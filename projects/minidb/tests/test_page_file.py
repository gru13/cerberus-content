"""Intent: Test that PageFile stores pages safely."""

import struct
import zlib
from pathlib import Path

import pytest

from minidb.pages import page_file
from minidb.pages.errors import (
    BodySizeError,
    DamagedFileError,
    DamagedPageError,
    DatabaseFullError,
    DatabaseOpenError,
    PageNumberError,
)
from minidb.pages.page_file import BODY_BYTES, PAGE_BYTES, PageFile


# :::hlp:::
def body_of(value: int) -> bytes:
    return bytes([value]) * BODY_BYTES


def make_file(path: Path, page_total: int) -> None:
    """Create a file; page n (from 1) holds the byte n."""
    with PageFile.create(path) as pages:
        for number in range(1, page_total):
            pages.add_page(body_of(number % 256))


def flip_byte(path: Path, position: int) -> None:
    data = bytearray(path.read_bytes())
    data[position] ^= 0x01
    path.write_bytes(data)


def change_header(path: Path, position: int, value: bytes) -> None:
    """Change bytes in the body of page 0 and give the page a correct checksum again."""
    data = bytearray(path.read_bytes())
    start = 8 + position
    data[start : start + len(value)] = value
    struct.pack_into("<I", data, 0, zlib.crc32(data[4:PAGE_BYTES]))
    path.write_bytes(data)


# :::tst:::unit:::
def test_create_writes_only_the_header_page(tmp_path: Path) -> None:
    path = tmp_path / "db"
    with PageFile.create(path) as pages:
        assert pages.page_count == 1
    data = path.read_bytes()
    assert len(data) == PAGE_BYTES
    assert struct.unpack_from("<II8sHH", data) == (
        zlib.crc32(data[4:]),
        0,
        b"MINIDB\0\0",
        1,
        4096,
    )
    assert data[20:] == bytes(PAGE_BYTES - 20)


def test_create_refuses_a_file_that_exists_and_keeps_it(tmp_path: Path) -> None:
    path = tmp_path / "db"
    path.write_bytes(b"keep me")
    with pytest.raises(DatabaseOpenError) as caught:
        PageFile.create(path)
    assert caught.value.details == {"reason": "FileExistsError"}
    assert path.read_bytes() == b"keep me"


@pytest.mark.parametrize("method", [PageFile.create, PageFile.open])
def test_missing_folder_gives_open_error(tmp_path: Path, method: object) -> None:
    assert callable(method)
    with pytest.raises(DatabaseOpenError) as caught:
        method(tmp_path / "no" / "db")
    assert caught.value.code == "pages.open.failed"
    assert str(caught.value) == "The database file cannot be opened. (reason=FileNotFoundError)"


@pytest.mark.parametrize("size", [0, 1, PAGE_BYTES - 1, PAGE_BYTES + 1])
def test_open_refuses_a_size_that_is_not_whole_pages(tmp_path: Path, size: int) -> None:
    path = tmp_path / "db"
    make_file(path, 2)
    path.write_bytes(path.read_bytes()[:size])
    with pytest.raises(DamagedFileError):
        PageFile.open(path)


@pytest.mark.parametrize("position", [0, 4, 8, PAGE_BYTES - 1])
def test_open_finds_a_flipped_byte_in_page_0(tmp_path: Path, position: int) -> None:
    path = tmp_path / "db"
    make_file(path, 1)
    flip_byte(path, position)
    with pytest.raises(DamagedPageError):
        PageFile.open(path)


@pytest.mark.parametrize(
    ("position", "value", "reason"),
    [
        (0, b"X", "wrong magic"),
        (8, struct.pack("<H", 2), "wrong version"),
        (10, struct.pack("<H", 8192), "wrong page size"),
    ],
)
def test_open_checks_each_header_field(
    tmp_path: Path, position: int, value: bytes, reason: str
) -> None:
    path = tmp_path / "db"
    make_file(path, 1)
    change_header(path, position, value)
    with pytest.raises(DamagedFileError) as caught:
        PageFile.open(path)
    assert caught.value.details["reason"] == reason


def test_added_pages_are_there_after_reopening(tmp_path: Path) -> None:
    path = tmp_path / "db"
    with PageFile.create(path) as pages:
        assert pages.add_page(body_of(1)) == 1
        assert pages.add_page(body_of(2)) == 2
    with PageFile.open(path) as pages:
        assert pages.page_count == 3
        assert pages.read_page(1) == body_of(1)
        assert pages.read_page(2) == body_of(2)


def test_write_page_changes_only_that_page(tmp_path: Path) -> None:
    path = tmp_path / "db"
    make_file(path, 4)
    with PageFile.open(path) as pages:
        pages.write_page(2, body_of(9))
    with PageFile.open(path) as pages:
        assert [pages.read_page(n) for n in (1, 2, 3)] == [body_of(1), body_of(9), body_of(3)]


def test_sync_makes_pages_visible_before_close(tmp_path: Path) -> None:
    path = tmp_path / "db"
    with PageFile.create(path) as pages:
        pages.add_page(body_of(5))
        pages.sync()
        assert path.read_bytes()[PAGE_BYTES + 8 :] == body_of(5)


def test_close_two_times_is_permitted(tmp_path: Path) -> None:
    pages = PageFile.create(tmp_path / "db")
    pages.close()
    pages.close()


@pytest.mark.parametrize("size", [0, BODY_BYTES - 1, BODY_BYTES + 1])
def test_wrong_body_size_changes_nothing(tmp_path: Path, size: int) -> None:
    path = tmp_path / "db"
    make_file(path, 2)
    before = path.read_bytes()
    with PageFile.open(path) as pages:
        with pytest.raises(BodySizeError):
            pages.add_page(bytes(size))
        with pytest.raises(BodySizeError):
            pages.write_page(1, bytes(size))
        assert pages.page_count == 2
    assert path.read_bytes() == before


@pytest.mark.parametrize("number", [-1, 0, 3, 4])
def test_page_number_outside_the_range_is_refused(tmp_path: Path, number: int) -> None:
    path = tmp_path / "db"
    make_file(path, 3)
    before = path.read_bytes()
    with PageFile.open(path) as pages:
        with pytest.raises(PageNumberError):
            pages.read_page(number)
        with pytest.raises(PageNumberError):
            pages.write_page(number, body_of(7))
    assert path.read_bytes() == before


def test_file_takes_pages_up_to_the_limit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(page_file, "PAGES_MAX", 3)
    path = tmp_path / "db"
    make_file(path, 3)
    before = path.read_bytes()
    with PageFile.open(path) as pages:
        with pytest.raises(DatabaseFullError):
            pages.add_page(body_of(3))
        assert pages.page_count == 3
    assert path.read_bytes() == before


def test_open_refuses_more_pages_than_the_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "db"
    make_file(path, 3)
    monkeypatch.setattr(page_file, "PAGES_MAX", 2)
    with pytest.raises(DamagedFileError):
        PageFile.open(path)


@pytest.mark.parametrize("position", [0, 4, 8, PAGE_BYTES - 1])
def test_read_finds_a_flipped_byte(tmp_path: Path, position: int) -> None:
    path = tmp_path / "db"
    make_file(path, 3)
    flip_byte(path, PAGE_BYTES + position)
    with PageFile.open(path) as pages:
        with pytest.raises(DamagedPageError) as caught:
            pages.read_page(1)
        assert caught.value.details["page"] == 1
        assert pages.read_page(2) == body_of(2)


def test_swapped_pages_are_found(tmp_path: Path) -> None:
    path = tmp_path / "db"
    make_file(path, 3)
    data = path.read_bytes()
    header, first, second = (data[n : n + PAGE_BYTES] for n in range(0, len(data), PAGE_BYTES))
    path.write_bytes(header + second + first)
    with PageFile.open(path) as pages:
        for number in (1, 2):
            with pytest.raises(DamagedPageError) as caught:
                pages.read_page(number)
            assert caught.value.details["reason"] == "wrong page number"


def test_page_cut_while_the_file_is_open_is_found(tmp_path: Path) -> None:
    path = tmp_path / "db"
    # Why: the file is larger than the read buffer, so the last read comes from the disk.
    make_file(path, 100)
    with PageFile.open(path) as pages:
        path.write_bytes(path.read_bytes()[:-1])
        with pytest.raises(DamagedPageError):
            pages.read_page(99)


def test_check_write_accepts_a_good_call_and_changes_nothing(tmp_path: Path) -> None:
    path = tmp_path / "db"
    make_file(path, 2)
    before = path.read_bytes()
    with PageFile.open(path) as pages:
        pages.check_write(1, body_of(7))
    assert path.read_bytes() == before


def test_check_write_refuses_a_wrong_number_and_a_wrong_size(tmp_path: Path) -> None:
    path = tmp_path / "db"
    make_file(path, 2)
    with PageFile.open(path) as pages:
        with pytest.raises(PageNumberError):
            pages.check_write(2, body_of(7))
        with pytest.raises(BodySizeError):
            pages.check_write(1, b"short")
