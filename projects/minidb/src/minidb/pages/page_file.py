"""Intent: Store numbered pages with checksums in one file."""

import os
import struct
import zlib
from pathlib import Path
from types import TracebackType
from typing import BinaryIO, Self

from minidb.pages.errors import (
    BodySizeError,
    DamagedFileError,
    DamagedPageError,
    DatabaseFullError,
    DatabaseOpenError,
    PageNumberError,
)

PAGE_BYTES = 4096
CHECKSUM = struct.Struct("<I")
PAGE_NUMBER = struct.Struct("<I")
BODY_BYTES = PAGE_BYTES - CHECKSUM.size - PAGE_NUMBER.size
# The start of the body of page 0: magic, format version, and page size.
FILE_HEADER = struct.Struct("<8sHH")
MAGIC = b"MINIDB\0\0"
FORMAT_VERSION = 1
# The maximum number of pages in a file, page 0 included.
PAGES_MAX = 2**20

# ==================== HELPERS ====================


def _pack_page(number: int, body: bytes | bytearray) -> bytes:
    """Put the checksum and the page number in front of a body."""
    checked = PAGE_NUMBER.pack(number) + body
    return CHECKSUM.pack(zlib.crc32(checked)) + checked


def _read_body(file: BinaryIO, number: int) -> bytes:
    """Read one page from the file and give its body after all checks.

    Functional: Never gives the bytes of a damaged page or of a page in the wrong place.
    Technical: Reads 4096 bytes, then checks the length, the CRC-32, and the stored number.
    Errors: DamagedPageError (short page, wrong checksum, or wrong page number).
    """
    file.seek(number * PAGE_BYTES)
    page = file.read(PAGE_BYTES)
    if len(page) != PAGE_BYTES:
        raise DamagedPageError(details={"page": number, "reason": "short page"})
    (checksum,) = CHECKSUM.unpack_from(page, 0)
    if checksum != zlib.crc32(page[CHECKSUM.size :]):
        raise DamagedPageError(details={"page": number, "reason": "wrong checksum"})
    (stored_number,) = PAGE_NUMBER.unpack_from(page, CHECKSUM.size)
    if stored_number != number:
        raise DamagedPageError(details={"page": number, "reason": "wrong page number"})
    return page[CHECKSUM.size + PAGE_NUMBER.size :]


def _check_file(file: BinaryIO) -> int:
    """Check an open database file and give its number of pages.

    Functional: Accepts only a file with whole pages and a correct page 0.
    Technical: Takes the size from a seek to the end; reads only page 0.
    Limits: At most PAGES_MAX pages.
    Errors: DamagedFileError (size, magic, version, page size), DamagedPageError (page 0).
    """
    size = file.seek(0, os.SEEK_END)
    if size == 0:
        raise DamagedFileError(details={"reason": "empty file"})
    if size % PAGE_BYTES != 0:
        raise DamagedFileError(details={"reason": "part of a page", "size": size})
    page_count = size // PAGE_BYTES
    if page_count > PAGES_MAX:
        raise DamagedFileError(details={"reason": "too many pages", "pages": page_count})
    magic, version, page_bytes = FILE_HEADER.unpack_from(_read_body(file, 0), 0)
    if magic != MAGIC:
        raise DamagedFileError(details={"reason": "wrong magic"})
    if version != FORMAT_VERSION:
        raise DamagedFileError(details={"reason": "wrong version", "version": version})
    if page_bytes != PAGE_BYTES:
        raise DamagedFileError(details={"reason": "wrong page size", "page_size": page_bytes})
    return page_count


def _check_body_size(body: bytes | bytearray) -> None:
    """Refuse a body that is not exactly BODY_BYTES long."""
    if len(body) != BODY_BYTES:
        raise BodySizeError(details={"size": len(body), "expected": BODY_BYTES})


# ==================== CORE ====================


# :::inf:::
class PageFile:
    """One database file as a list of pages; page 0 is the file header."""

    def __init__(self, file: BinaryIO, page_count: int) -> None:
        """Wrap a checked file; callers use `create` or `open`."""
        self._file = file
        self._page_count = page_count

    @classmethod
    def create(cls, path: Path) -> Self:
        """Create a new database file that has only page 0.

        Functional: Never changes a file that exists.
        Technical: Opens with mode "x+b", writes the header page, and flushes it.
        Errors: DatabaseOpenError (the file exists, or any other OSError).
        """
        header = FILE_HEADER.pack(MAGIC, FORMAT_VERSION, PAGE_BYTES).ljust(BODY_BYTES, b"\0")
        try:
            file = path.open("x+b")
            try:
                file.write(_pack_page(0, header))
                file.flush()
            except OSError:
                file.close()
                raise
        except OSError as exc:
            raise DatabaseOpenError(details={"reason": type(exc).__name__}) from exc
        return cls(file, 1)

    @classmethod
    def open(cls, path: Path) -> Self:
        """Open a database file that exists.

        Functional: Gives a PageFile only when the size and page 0 are correct.
        Technical: Opens with mode "r+b"; closes the file again when a check fails.
        Errors: DatabaseOpenError (any OSError), DamagedFileError, DamagedPageError (page 0).
        """
        page_count = 0
        try:
            file = path.open("r+b")
            try:
                page_count = _check_file(file)
            finally:
                # The count is still 0 only when a check failed.
                if page_count == 0:
                    file.close()
        except OSError as exc:
            raise DatabaseOpenError(details={"reason": type(exc).__name__}) from exc
        return cls(file, page_count)

    @property
    def page_count(self) -> int:
        """Give the number of pages, page 0 included."""
        return self._page_count

    def _check_number(self, number: int) -> None:
        """Refuse page 0 and each number that is not in the file."""
        if not 1 <= number < self._page_count:
            raise PageNumberError(details={"page": number, "page_count": self._page_count})

    def _write(self, number: int, body: bytes | bytearray) -> None:
        """Write one whole page at its place in the file."""
        self._file.seek(number * PAGE_BYTES)
        self._file.write(_pack_page(number, body))

    def add_page(self, body: bytes | bytearray) -> int:
        """Append a page to the end of the file and give its number.

        Functional: A refused call changes nothing.
        Technical: Writes at the old page count, then adds 1 to the count.
        Limits: PAGES_MAX pages in a file.
        Errors: BodySizeError (not BODY_BYTES long), DatabaseFullError (no more pages).
        """
        _check_body_size(body)
        if self._page_count >= PAGES_MAX:
            raise DatabaseFullError(details={"pages_max": PAGES_MAX})
        number = self._page_count
        self._write(number, body)
        self._page_count += 1
        return number

    def read_page(self, number: int) -> bytes:
        """Give the body of one page.

        Functional: Never gives page 0 or the bytes of a damaged page.
        Technical: Checks the number, then reads and checks the page.
        Errors: PageNumberError (outside 1 to page_count - 1), DamagedPageError.
        """
        self._check_number(number)
        return _read_body(self._file, number)

    def check_write(self, number: int, body: bytes | bytearray) -> None:
        """Refuse a page number or a body that `write_page` cannot use.

        Functional: Changes nothing; a call without an error means the write is permitted.
        Technical: Checks the number first, then the length of the body.
        Errors: PageNumberError (outside 1 to page_count - 1), BodySizeError.
        """
        self._check_number(number)
        _check_body_size(body)

    def write_page(self, number: int, body: bytes | bytearray) -> None:
        """Replace the body of a page that exists.

        Functional: A refused call changes nothing. Use `sync` to make the change durable.
        Technical: Writes a new checksum, the number, and the body over the old page.
        Errors: PageNumberError (outside 1 to page_count - 1), BodySizeError.
        """
        self.check_write(number, body)
        self._write(number, body)

    def sync(self) -> None:
        """Send all written pages to the disk."""
        self._file.flush()
        os.fsync(self._file.fileno())

    def close(self) -> None:
        """Close the file; a second call does nothing."""
        self._file.close()

    def __enter__(self) -> Self:
        """Give the PageFile to a `with` block."""
        return self

    def __exit__(
        self,
        error_type: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the file at the end of a `with` block."""
        self.close()
