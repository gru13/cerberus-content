"""Intent: Keep rows of different lengths in the body of one page."""

import struct
from typing import Self

from minidb.pages.errors import (
    BodySizeError,
    DamagedPageError,
    PageFullError,
    RowTooLongError,
    SlotEmptyError,
    SlotNumberError,
)
from minidb.pages.page_file import BODY_BYTES

# The start of the body: slot count and rows start.
PAGE_START = struct.Struct("<HH")
# One slot: row offset and row length. A deleted slot has 0 and 0.
SLOT = struct.Struct("<HH")
# The longest row in an empty page, which also needs one slot.
ROW_BYTES_MAX = BODY_BYTES - PAGE_START.size - SLOT.size

# ==================== HELPERS ====================


def _slot_position(slot: int) -> int:
    """Give the place of a slot in the body."""
    return PAGE_START.size + slot * SLOT.size


def _check_layout(body: bytes | bytearray) -> None:
    """Check that a body is a correct row page.

    Functional: Refuses each body that could make a later operation read or write wrong bytes.
    Technical: Checks the start fields, then each slot, then sorted rows for overlaps.
    Limits: At most 1021 slots, because the slot list must end before the rows start.
    Errors: DamagedPageError with the reason.
    """
    slot_count, rows_start = PAGE_START.unpack_from(body, 0)
    if rows_start > BODY_BYTES:
        raise DamagedPageError(details={"reason": "rows start after the end"})
    if _slot_position(slot_count) > rows_start:
        raise DamagedPageError(details={"reason": "slot list passes rows start"})
    used_parts: list[tuple[int, int]] = []
    for slot in range(slot_count):
        offset, length = SLOT.unpack_from(body, _slot_position(slot))
        if offset == 0:
            if length != 0:
                raise DamagedPageError(details={"reason": "deleted slot with a length"})
            continue
        if offset < rows_start:
            raise DamagedPageError(details={"reason": "row before rows start", "slot": slot})
        if offset + length > BODY_BYTES:
            raise DamagedPageError(details={"reason": "row after the end", "slot": slot})
        if length > 0:
            used_parts.append((offset, offset + length))
    previous_end = rows_start
    for start, end in sorted(used_parts):
        if start < previous_end:
            raise DamagedPageError(details={"reason": "rows overlap"})
        previous_end = end


# ==================== CORE ====================


# :::bl:::
# slot numbers never change
class RowPage:
    """Rows in one page body: the slot list grows up, and the rows grow down from the end."""

    def __init__(self) -> None:
        """Make an empty page."""
        self._body = bytearray(BODY_BYTES)
        PAGE_START.pack_into(self._body, 0, 0, BODY_BYTES)

    @classmethod
    def from_bytes(cls, body: bytes | bytearray) -> Self:
        """Make a page from a stored body.

        Functional: Gives a page only for a correct body; later changes do not touch `body`.
        Technical: Checks the size and the layout, then copies the bytes.
        Errors: BodySizeError (not BODY_BYTES long), DamagedPageError (wrong layout).
        """
        if len(body) != BODY_BYTES:
            raise BodySizeError(details={"size": len(body), "expected": BODY_BYTES})
        _check_layout(body)
        page = cls()
        page._body[:] = body
        return page

    def to_bytes(self) -> bytes:
        """Give a copy of the page body."""
        return bytes(self._body)

    def _start(self) -> tuple[int, int]:
        """Give the slot count and the rows start."""
        slot_count, rows_start = PAGE_START.unpack_from(self._body, 0)
        return slot_count, rows_start

    def _slot(self, slot: int) -> tuple[int, int]:
        """Give the row offset and the row length of a slot in the list."""
        offset, length = SLOT.unpack_from(self._body, _slot_position(slot))
        return offset, length

    def _live_slot(self, slot: int) -> tuple[int, int]:
        """Give the offset and length of a slot that holds a row.

        Functional: Refuses a slot that is not in the list or has no row.
        Technical: Checks the number against the slot count, then the offset against 0.
        Errors: SlotNumberError, SlotEmptyError.
        """
        slot_count, _ = self._start()
        if not 0 <= slot < slot_count:
            raise SlotNumberError(details={"slot": slot, "slot_count": slot_count})
        offset, length = self._slot(slot)
        if offset == 0:
            raise SlotEmptyError(details={"slot": slot})
        return offset, length

    def _deleted_slot(self) -> int | None:
        """Give the lowest deleted slot, or None when each slot has a row.

        Functional: Lets `insert` use an old slot again.
        Technical: Looks at the slots from 0 up; a deleted slot has offset 0.
        """
        slot_count, _ = self._start()
        for slot in range(slot_count):
            if self._slot(slot)[0] == 0:
                return slot
        return None

    def _unused_bytes(self) -> int:
        """Count all bytes that no start field, slot, or live row uses.

        Functional: Includes the holes between rows, which compaction can collect.
        Technical: Subtracts the slot list and each row length from the body size.
        """
        slot_count, _ = self._start()
        row_bytes = sum(self._slot(slot)[1] for slot in range(slot_count))
        return BODY_BYTES - _slot_position(slot_count) - row_bytes

    @property
    def free_bytes(self) -> int:
        """Give the length of the longest row that `insert` accepts now.

        Functional: Gives 0 when no row with 1 byte or more fits.
        Technical: A new slot costs 4 bytes; a deleted slot costs nothing.
        """
        free = self._unused_bytes()
        if self._deleted_slot() is None:
            free -= SLOT.size
        return max(free, 0)

    def _compact(self) -> None:
        """Move all live rows together at the end of the body.

        Functional: Makes one free part from all holes. Slot numbers and rows do not change.
        Technical: Copies the rows out, then writes them again from the end down.
        """
        slot_count, _ = self._start()
        live_rows = self.rows()
        rows_start = BODY_BYTES
        for slot, row in live_rows:
            rows_start -= len(row)
            self._body[rows_start : rows_start + len(row)] = row
            SLOT.pack_into(self._body, _slot_position(slot), rows_start, len(row))
        PAGE_START.pack_into(self._body, 0, slot_count, rows_start)

    # the caller checks space
    def _place(self, slot: int, row: bytes, slot_count_new: int) -> None:
        """Put a row below the other rows and point the slot at it.

        Functional: Works only after the caller made sure that the row fits.
        Technical: Compacts first when the gap below the rows is too small.
        """
        _, rows_start = self._start()
        if rows_start - _slot_position(slot_count_new) < len(row):
            self._compact()
            _, rows_start = self._start()
        offset = rows_start - len(row)
        self._body[offset:rows_start] = row
        SLOT.pack_into(self._body, _slot_position(slot), offset, len(row))
        PAGE_START.pack_into(self._body, 0, slot_count_new, offset)

    def insert(self, row: bytes) -> int:
        """Add a row and give its slot number.

        Functional: Uses the lowest deleted slot first. A refused call changes nothing.
        Technical: Checks the total space, then places the row, with compaction if needed.
        Limits: ROW_BYTES_MAX bytes for each row.
        Errors: RowTooLongError (can never fit), PageFullError (does not fit now).
        """
        if len(row) > ROW_BYTES_MAX:
            raise RowTooLongError(details={"size": len(row), "size_max": ROW_BYTES_MAX})
        slot_count, _ = self._start()
        deleted = self._deleted_slot()
        slot = slot_count if deleted is None else deleted
        slot_bytes = SLOT.size if deleted is None else 0
        if len(row) + slot_bytes > self._unused_bytes():
            raise PageFullError(details={"size": len(row), "free": self.free_bytes})
        self._place(slot, row, max(slot_count, slot + 1))
        return slot

    def read(self, slot: int) -> bytes:
        """Give the row in a slot.

        Functional: Gives a copy, so a later change of the page does not change it.
        Technical: Checks the slot, then copies the bytes at its offset.
        Errors: SlotNumberError, SlotEmptyError.
        """
        offset, length = self._live_slot(slot)
        return bytes(self._body[offset : offset + length])

    def replace(self, slot: int, row: bytes) -> None:
        """Change the row in a slot and keep the slot number.

        Functional: A refused call changes nothing.
        Technical: Writes in place when not longer; else frees the old row and places the new one.
        Limits: ROW_BYTES_MAX bytes for each row.
        Errors: SlotNumberError, SlotEmptyError, RowTooLongError, PageFullError.
        """
        offset, length = self._live_slot(slot)
        if len(row) > ROW_BYTES_MAX:
            raise RowTooLongError(details={"size": len(row), "size_max": ROW_BYTES_MAX})
        if len(row) <= length:
            self._body[offset : offset + len(row)] = row
            SLOT.pack_into(self._body, _slot_position(slot), offset, len(row))
            return
        # The space of the old row is also free for the new row.
        free = self._unused_bytes() + length
        if len(row) > free:
            raise PageFullError(details={"size": len(row), "free": free})
        slot_count, _ = self._start()
        SLOT.pack_into(self._body, _slot_position(slot), 0, 0)
        self._place(slot, row, slot_count)

    def delete(self, slot: int) -> None:
        """Remove the row in a slot.

        Functional: The slot stays in the list, and a later `insert` can use it.
        Technical: Sets the slot to 0 and 0; the bytes become a hole until compaction.
        Errors: SlotNumberError, SlotEmptyError.
        """
        self._live_slot(slot)
        SLOT.pack_into(self._body, _slot_position(slot), 0, 0)

    def rows(self) -> list[tuple[int, bytes]]:
        """Give each slot number and row, in slot order.

        Functional: Leaves out deleted slots.
        Technical: Reads each slot with an offset that is not 0; O(slots).
        """
        slot_count, _ = self._start()
        live_slots = (slot for slot in range(slot_count) if self._slot(slot)[0] != 0)
        return [(slot, self.read(slot)) for slot in live_slots]
