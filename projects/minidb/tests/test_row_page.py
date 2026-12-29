"""Intent: Test that RowPage keeps rows correct in one page body.

Why: one file for one class; the limit tests and the random test stay together.
"""

import random
import struct

import pytest

from minidb.pages.errors import (
    BodySizeError,
    DamagedPageError,
    PageFullError,
    RowTooLongError,
    SlotEmptyError,
    SlotNumberError,
)
from minidb.pages.page_file import BODY_BYTES
from minidb.pages.row_page import ROW_BYTES_MAX, RowPage


# :::hlp:::
def make_body(slot_count: int, rows_start: int, *slots: tuple[int, int]) -> bytes:
    """Build a body from raw numbers, also wrong ones."""
    body = bytearray(BODY_BYTES)
    struct.pack_into("<HH", body, 0, slot_count, rows_start)
    for slot, (offset, length) in enumerate(slots):
        struct.pack_into("<HH", body, 4 + slot * 4, offset, length)
    return bytes(body)


def page_with_holes() -> RowPage:
    """Make a full page with rows of 1000, 1000, 1000 and 1068 bytes; delete slots 0 and 2."""
    page = RowPage()
    for letter, size in ((b"a", 1000), (b"b", 1000), (b"c", 1000), (b"d", 1068)):
        page.insert(letter * size)
    page.delete(0)
    page.delete(2)
    return page


# :::tst:::unit:::
def test_empty_page_layout() -> None:
    page = RowPage()
    assert page.to_bytes() == make_body(0, BODY_BYTES)
    assert page.rows() == []
    assert page.free_bytes == ROW_BYTES_MAX == 4080


def test_rows_grow_down_and_slots_grow_up() -> None:
    page = RowPage()
    assert page.insert(b"abc") == 0
    assert page.insert(b"de") == 1
    assert page.to_bytes()[:12] == struct.pack("<HHHHHH", 2, 4083, 4085, 3, 4083, 2)
    assert page.to_bytes()[4083:] == b"deabc"
    assert page.free_bytes == BODY_BYTES - 4 - 3 * 4 - 5


def test_empty_row_is_a_real_row() -> None:
    page = RowPage()
    page.insert(b"")
    assert page.rows() == [(0, b"")]
    assert RowPage.from_bytes(page.to_bytes()).read(0) == b""


@pytest.mark.parametrize("size", [ROW_BYTES_MAX - 1, ROW_BYTES_MAX])
def test_long_row_fits_in_an_empty_page(size: int) -> None:
    page = RowPage()
    page.insert(b"x" * size)
    assert page.read(0) == b"x" * size


def test_row_over_the_maximum_is_too_long() -> None:
    page = RowPage()
    page.insert(b"a")
    before = page.to_bytes()
    with pytest.raises(RowTooLongError):
        page.insert(b"x" * (ROW_BYTES_MAX + 1))
    with pytest.raises(RowTooLongError):
        page.replace(0, b"x" * (ROW_BYTES_MAX + 1))
    assert page.to_bytes() == before


@pytest.mark.parametrize("spare", [0, 1])
def test_row_of_free_bytes_size_fits(spare: int) -> None:
    page = RowPage()
    page.insert(b"a" * 100)
    size = page.free_bytes - spare
    page.insert(b"b" * size)
    assert page.read(1) == b"b" * size


def test_row_one_byte_over_free_bytes_is_refused() -> None:
    page = RowPage()
    page.insert(b"a" * 100)
    before = page.to_bytes()
    with pytest.raises(PageFullError):
        page.insert(b"b" * (page.free_bytes + 1))
    assert page.to_bytes() == before


@pytest.mark.parametrize("unused", [0, 1, 3, 4])
def test_empty_row_needs_four_bytes_for_its_slot(unused: int) -> None:
    page = RowPage()
    page.insert(b"a" * (ROW_BYTES_MAX - unused))
    assert page.free_bytes == 0
    if unused < 4:
        with pytest.raises(PageFullError):
            page.insert(b"")
    else:
        assert page.insert(b"") == 1


def test_deleted_slot_needs_no_new_slot_bytes() -> None:
    page = RowPage()
    page.insert(b"a")
    page.insert(b"b" * (BODY_BYTES - 4 - 2 * 4 - 1))
    page.delete(0)
    assert page.free_bytes == 1
    assert page.insert(b"c") == 0
    assert page.free_bytes == 0


def test_insert_reuses_the_lowest_deleted_slot() -> None:
    page = RowPage()
    for row in (b"a", b"b", b"c", b"d"):
        page.insert(row)
    page.delete(2)
    page.delete(1)
    assert page.insert(b"e") == 1
    assert page.insert(b"f") == 2
    assert page.insert(b"g") == 4


def test_insert_compacts_split_free_space() -> None:
    page = page_with_holes()
    assert page.free_bytes == 2000
    assert page.insert(b"e" * 2000) == 0
    assert page.rows() == [(0, b"e" * 2000), (1, b"b" * 1000), (3, b"d" * 1068)]
    assert page.free_bytes == 0
    RowPage.from_bytes(page.to_bytes())


def test_new_slot_is_possible_after_compaction() -> None:
    page = RowPage()
    page.insert(b"a" * 100)
    page.insert(b"b" * (ROW_BYTES_MAX - 104))
    page.replace(0, b"")
    assert page.insert(b"c" * 96) == 2
    assert page.read(1) == b"b" * (ROW_BYTES_MAX - 104)
    assert page.read(2) == b"c" * 96


@pytest.mark.parametrize("size", [0, 2, 3])
def test_replace_that_is_not_longer_stays_in_place(size: int) -> None:
    page = RowPage()
    page.insert(b"abc")
    page.replace(0, b"z" * size)
    assert page.read(0) == b"z" * size
    assert struct.unpack_from("<HH", page.to_bytes(), 4) == (BODY_BYTES - 3, size)


def test_replace_with_a_longer_row_keeps_the_slot() -> None:
    page = RowPage()
    page.insert(b"a")
    page.insert(b"b")
    page.replace(0, b"long row")
    assert page.rows() == [(0, b"long row"), (1, b"b")]


def test_replace_can_use_the_space_of_the_old_row() -> None:
    page = page_with_holes()
    page.replace(1, b"z" * 3000)
    assert page.rows() == [(1, b"z" * 3000), (3, b"d" * 1068)]
    assert page.free_bytes == 0


def test_replace_one_byte_too_long_changes_nothing() -> None:
    page = page_with_holes()
    before = page.to_bytes()
    with pytest.raises(PageFullError):
        page.replace(1, b"z" * 3001)
    assert page.to_bytes() == before


def test_delete_leaves_an_all_zero_slot() -> None:
    page = RowPage()
    page.insert(b"abc")
    page.delete(0)
    assert page.to_bytes()[4:8] == bytes(4)
    assert page.rows() == []


@pytest.mark.parametrize("slot", [-1, 1, 2])
def test_slot_number_outside_the_list_is_refused(slot: int) -> None:
    page = RowPage()
    page.insert(b"a")
    before = page.to_bytes()
    with pytest.raises(SlotNumberError):
        page.read(slot)
    with pytest.raises(SlotNumberError):
        page.replace(slot, b"b")
    with pytest.raises(SlotNumberError):
        page.delete(slot)
    assert page.to_bytes() == before


def test_deleted_slot_is_refused() -> None:
    page = RowPage()
    page.insert(b"a")
    page.delete(0)
    before = page.to_bytes()
    with pytest.raises(SlotEmptyError):
        page.read(0)
    with pytest.raises(SlotEmptyError):
        page.replace(0, b"b")
    with pytest.raises(SlotEmptyError):
        page.delete(0)
    assert page.to_bytes() == before


@pytest.mark.parametrize("size", [BODY_BYTES - 1, BODY_BYTES + 1])
def test_from_bytes_needs_the_exact_size(size: int) -> None:
    with pytest.raises(BodySizeError):
        RowPage.from_bytes(bytes(size))


def test_from_bytes_copies_the_body() -> None:
    body = bytearray(RowPage().to_bytes())
    page = RowPage.from_bytes(body)
    page.insert(b"a")
    assert body == RowPage().to_bytes()


@pytest.mark.parametrize(
    "body",
    [
        make_body(0, BODY_BYTES),
        make_body(1, 8, (8, 4080)),
        make_body(1021, BODY_BYTES),
        make_body(2, 4000, (4000, 10), (4010, 78)),
        make_body(2, 4000, (4000, 88), (4010, 0)),
    ],
    ids=["empty", "longest row", "most slots", "rows that touch", "empty row inside a row"],
)
def test_from_bytes_accepts_a_body_at_the_limit(body: bytes) -> None:
    assert RowPage.from_bytes(body).to_bytes() == body


@pytest.mark.parametrize(
    "body",
    [
        make_body(0, BODY_BYTES + 1),
        make_body(1, 7),
        make_body(1022, BODY_BYTES),
        make_body(1, 4000, (0, 1)),
        make_body(1, 4000, (3999, 1)),
        make_body(1, 4000, (4000, 89)),
        make_body(1, 4000, (BODY_BYTES + 1, 0)),
        make_body(2, 4000, (4000, 11), (4010, 5)),
    ],
    ids=[
        "rows start after the end",
        "slot list passes rows start",
        "too many slots",
        "deleted slot with a length",
        "row before rows start",
        "row after the end",
        "empty row after the end",
        "rows overlap",
    ],
)
def test_from_bytes_refuses_a_wrong_layout(body: bytes) -> None:
    with pytest.raises(DamagedPageError):
        RowPage.from_bytes(body)


def test_random_operations_match_a_dictionary() -> None:
    # Why: a fixed seed gives the same operations in each run.
    chance = random.Random(20261225)  # noqa: S311
    page = RowPage()
    model: dict[int, bytes] = {}
    slot_count = 0
    refused_count = 0
    for step in range(3000):
        action = chance.choice(["insert", "insert", "replace", "delete"])
        row = bytes([step % 256]) * chance.choice([0, chance.randrange(60), chance.randrange(900)])
        unused = BODY_BYTES - 4 - 4 * slot_count - sum(map(len, model.values()))
        before = page.to_bytes()
        if action == "insert" or not model:
            deleted = [slot for slot in range(slot_count) if slot not in model]
            if len(row) + (0 if deleted else 4) > unused:
                with pytest.raises(PageFullError):
                    page.insert(row)
                assert page.to_bytes() == before
                refused_count += 1
            else:
                slot = page.insert(row)
                assert slot == (deleted[0] if deleted else slot_count)
                model[slot] = row
                slot_count = max(slot_count, slot + 1)
        elif action == "replace":
            slot = chance.choice(sorted(model))
            if len(row) > unused + len(model[slot]):
                with pytest.raises(PageFullError):
                    page.replace(slot, row)
                assert page.to_bytes() == before
                refused_count += 1
            else:
                page.replace(slot, row)
                model[slot] = row
        else:
            slot = chance.choice(sorted(model))
            page.delete(slot)
            del model[slot]
        assert page.rows() == sorted(model.items())
        if step % 50 == 0:
            assert RowPage.from_bytes(page.to_bytes()).rows() == sorted(model.items())
    assert refused_count > 0
