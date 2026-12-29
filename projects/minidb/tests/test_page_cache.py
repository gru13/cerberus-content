"""Intent: Test that PageCache loses no change."""

import random
from collections.abc import Iterator
from pathlib import Path
from typing import BinaryIO

import pytest

from minidb.cache.errors import CacheSizeError
from minidb.cache.page_cache import PageCache
from minidb.pages.errors import BodySizeError, DamagedPageError, PageNumberError
from minidb.pages.page_file import BODY_BYTES, PAGE_BYTES, PageFile


# :::hlp:::
def body_of(value: int) -> bytes:
    return bytes([value]) * BODY_BYTES


class RecordingPageFile(PageFile):
    """A PageFile that records its calls and can make `write_page` fail."""

    def __init__(self, file: BinaryIO, page_count: int) -> None:
        super().__init__(file, page_count)
        self.calls: list[tuple[str, int]] = []
        # The page numbers whose write fails.
        self.failing: set[int] = set()

    def read_page(self, number: int) -> bytes:
        self.calls.append(("read", number))
        return super().read_page(number)

    def write_page(self, number: int, body: bytes | bytearray) -> None:
        self.calls.append(("write", number))
        if number in self.failing:
            message = "write fails on demand"
            raise OSError(message)
        super().write_page(number, body)

    def sync(self) -> None:
        self.calls.append(("sync", 0))
        super().sync()


@pytest.fixture
def pages(tmp_path: Path) -> Iterator[RecordingPageFile]:
    """A file in which page n (1 to 4) holds the byte n."""
    with RecordingPageFile.create(tmp_path / "db") as file:
        for number in range(1, 5):
            file.add_page(body_of(number))
        yield file


def read_from_disk(path: Path, number: int) -> bytes:
    with PageFile.open(path) as other:
        return other.read_page(number)


# :::tst:::unit:::
@pytest.mark.parametrize("size", [0, -1])
def test_size_below_one_is_refused(pages: RecordingPageFile, size: int) -> None:
    with pytest.raises(CacheSizeError) as caught:
        PageCache(pages, size)
    assert caught.value.code == "cache.size"
    assert caught.value.details == {"size": size, "size_min": 1}


def test_second_read_comes_from_memory(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 2)
    assert cache.read(1) == body_of(1)
    assert cache.read(1) == body_of(1)
    assert pages.calls == [("read", 1)]
    assert (cache.hits, cache.misses) == (1, 1)


def test_cache_of_size_one_holds_the_last_page(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 1)
    for number in (1, 2, 1):
        assert cache.read(number) == body_of(number)
    assert cache.numbers == [1]
    assert (cache.hits, cache.misses) == (0, 3)


def test_read_makes_a_page_most_recently_used(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 2)
    cache.read(1)
    cache.read(2)
    cache.read(1)
    cache.read(3)
    assert cache.numbers == [1, 3]


def test_write_makes_a_page_most_recently_used(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 2)
    cache.read(1)
    cache.read(2)
    cache.write(1, body_of(9))
    cache.read(3)
    assert cache.numbers == [1, 3]


def test_add_keeps_the_new_page_as_most_recently_used(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 2)
    cache.read(1)
    cache.read(2)
    assert cache.add(body_of(5)) == 5
    assert cache.numbers == [2, 5]
    assert cache.read(5) == body_of(5)
    assert (cache.hits, cache.misses) == (1, 2)


def test_write_does_not_touch_the_file_or_the_counts(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 2)
    cache.write(1, body_of(9))
    assert cache.read(1) == body_of(9)
    assert pages.calls == []
    assert (cache.hits, cache.misses) == (1, 0)


def test_write_of_a_cached_page_removes_no_page(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 2)
    cache.write(1, body_of(8))
    cache.write(2, body_of(8))
    cache.write(1, body_of(9))
    assert cache.numbers == [2, 1]
    assert pages.calls == []


def test_unchanged_page_is_not_written_when_it_leaves(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 1)
    cache.read(1)
    cache.read(2)
    assert pages.calls == [("read", 1), ("read", 2)]


def test_changed_page_is_written_once_when_it_leaves(
    pages: RecordingPageFile, tmp_path: Path
) -> None:
    cache = PageCache(pages, 1)
    cache.write(1, body_of(9))
    cache.read(2)
    assert cache.read(1) == body_of(9)
    assert pages.calls.count(("write", 1)) == 1
    pages.sync()
    assert read_from_disk(tmp_path / "db", 1) == body_of(9)


@pytest.mark.parametrize("operation", ["read", "write"])
def test_failed_write_of_the_old_page_keeps_the_change(
    pages: RecordingPageFile, operation: str
) -> None:
    cache = PageCache(pages, 1)
    cache.write(1, body_of(9))
    pages.failing = {1}
    with pytest.raises(OSError, match="on demand"):
        if operation == "read":
            cache.read(2)
        else:
            cache.write(2, body_of(8))
    assert cache.numbers == [1]
    assert (cache.hits, cache.misses) == (0, 0)
    pages.failing = set()
    if operation == "read":
        cache.read(2)
    else:
        cache.write(2, body_of(8))
    assert cache.numbers == [2]
    assert pages.read_page(1) == body_of(9)


def test_failed_write_of_the_old_page_adds_no_page(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 1)
    cache.write(1, body_of(9))
    pages.failing = {1}
    with pytest.raises(OSError, match="on demand"):
        cache.add(body_of(5))
    assert pages.page_count == 5
    assert cache.numbers == [1]
    pages.failing = set()
    assert cache.add(body_of(5)) == 5
    assert pages.read_page(1) == body_of(9)


def test_flush_writes_changed_pages_in_number_order(
    pages: RecordingPageFile, tmp_path: Path
) -> None:
    cache = PageCache(pages, 4)
    cache.write(3, body_of(7))
    cache.read(2)
    cache.write(1, body_of(9))
    pages.calls.clear()
    cache.flush()
    assert pages.calls == [("write", 1), ("write", 3), ("sync", 0)]
    assert cache.numbers == [3, 2, 1]
    assert read_from_disk(tmp_path / "db", 1) == body_of(9)
    assert read_from_disk(tmp_path / "db", 3) == body_of(7)


def test_second_flush_writes_nothing_but_syncs(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 2)
    cache.write(1, body_of(9))
    cache.flush()
    pages.calls.clear()
    cache.flush()
    assert pages.calls == [("sync", 0)]


def test_failed_flush_keeps_the_unsaved_pages_marked(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 3)
    for number in (1, 2, 3):
        cache.write(number, body_of(9))
    pages.failing = {2}
    with pytest.raises(OSError, match="on demand"):
        cache.flush()
    assert pages.calls == [("write", 1), ("write", 2)]
    pages.failing = set()
    pages.calls.clear()
    cache.flush()
    assert pages.calls == [("write", 2), ("write", 3), ("sync", 0)]


def test_damaged_page_is_not_kept_or_counted(pages: RecordingPageFile, tmp_path: Path) -> None:
    pages.sync()
    data = bytearray((tmp_path / "db").read_bytes())
    data[2 * PAGE_BYTES + 100] ^= 0x01
    (tmp_path / "db").write_bytes(data)
    cache = PageCache(pages, 1)
    cache.read(1)
    with pytest.raises(DamagedPageError):
        cache.read(2)
    assert cache.numbers == [1]
    assert (cache.hits, cache.misses) == (0, 1)


@pytest.mark.parametrize("number", [0, 5])
def test_wrong_number_changes_nothing(pages: RecordingPageFile, number: int) -> None:
    cache = PageCache(pages, 1)
    cache.write(1, body_of(9))
    with pytest.raises(PageNumberError):
        cache.read(number)
    with pytest.raises(PageNumberError):
        cache.write(number, body_of(8))
    assert cache.numbers == [1]
    assert (cache.hits, cache.misses) == (0, 0)
    assert ("write", 1) not in pages.calls


def test_wrong_body_size_keeps_the_old_body(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 1)
    cache.write(1, body_of(9))
    for number in (1, 2):
        with pytest.raises(BodySizeError):
            cache.write(number, b"short")
    assert cache.read(1) == body_of(9)
    assert ("write", 1) not in pages.calls


def test_later_change_of_a_written_bytearray_has_no_effect(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 1)
    body = bytearray(body_of(9))
    cache.write(1, body)
    body[0] = 0
    assert cache.read(1) == body_of(9)


def test_later_change_of_an_added_bytearray_has_no_effect(pages: RecordingPageFile) -> None:
    cache = PageCache(pages, 1)
    body = bytearray(body_of(9))
    number = cache.add(body)
    body[0] = 0
    assert cache.read(number) == body_of(9)


@pytest.mark.parametrize("size", [1, 2, 5, 20])
def test_many_steps_give_the_same_bodies_as_a_dict(tmp_path: Path, size: int) -> None:
    # A fixed seed gives the same steps in each run.
    chooser = random.Random(1)  # noqa: S311
    expected: dict[int, bytes] = {}
    with PageFile.create(tmp_path / "db") as file:
        cache = PageCache(file, size)
        for step in range(400):
            body = body_of(step % 256)
            action = chooser.choice(["add", "read", "write", "flush"])
            if action == "add" or not expected:
                expected[cache.add(body)] = body
            elif action == "read":
                number = chooser.choice(list(expected))
                assert cache.read(number) == expected[number]
            elif action == "write":
                number = chooser.choice(list(expected))
                cache.write(number, body)
                expected[number] = body
            else:
                cache.flush()
            assert len(cache.numbers) <= size
        cache.flush()
    with PageFile.open(tmp_path / "db") as file:
        assert {number: file.read_page(number) for number in expected} == expected
