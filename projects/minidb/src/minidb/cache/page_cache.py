"""Intent: Keep recently used pages in memory."""

from collections import OrderedDict
from dataclasses import dataclass

from minidb.cache.errors import CacheSizeError
from minidb.pages.page_file import PageFile

# The smallest number of pages that a cache can hold.
SIZE_MIN = 1

# ==================== DATA ====================


# :::sch:::
@dataclass
class CachedPage:
    """One page in memory."""

    body: bytes
    # True when the file does not have this body yet.
    changed: bool


# ==================== CORE ====================


# :::inf:::
# flush saves changes
class PageCache:
    """Pages of one PageFile in memory, with a fixed maximum number.

    A change is in the file only after `flush`, or when the page leaves the cache.
    The caller closes the PageFile, after the last `flush`.
    """

    def __init__(self, pages: PageFile, size_max: int) -> None:
        """Make an empty cache in front of an open PageFile.

        Functional: Holds at most `size_max` pages.
        Technical: An OrderedDict keeps the pages, the least recently used first.
        Limits: `size_max` is SIZE_MIN or more.
        Errors: CacheSizeError (`size_max` is less than SIZE_MIN).
        """
        if size_max < SIZE_MIN:
            raise CacheSizeError(details={"size": size_max, "size_min": SIZE_MIN})
        self._pages = pages
        self._size_max = size_max
        self._cached: OrderedDict[int, CachedPage] = OrderedDict()
        self._hits = 0
        self._misses = 0

    @property
    def hits(self) -> int:
        """Give the number of reads that found the page in memory."""
        return self._hits

    @property
    def misses(self) -> int:
        """Give the number of reads that got the page from the file."""
        return self._misses

    @property
    def numbers(self) -> list[int]:
        """Give the page numbers in memory, the least recently used first."""
        return list(self._cached)

    def _make_room(self) -> None:
        """Remove the least recently used page when the cache is full.

        Functional: A change is never lost. A failed write keeps the page in memory.
        Technical: Writes a changed page to the file first, then removes it.
        Errors: OSError (the changed page cannot be written).
        """
        if len(self._cached) < self._size_max:
            return
        number = next(iter(self._cached))
        oldest = self._cached[number]
        if oldest.changed:
            self._pages.write_page(number, oldest.body)
        del self._cached[number]

    def read(self, number: int) -> bytes:
        """Give the body of one page, from memory when possible.

        Functional: A refused read keeps no page and counts nothing.
        Technical: Reads the file before it makes room, so an error changes nothing.
        Errors: PageNumberError, DamagedPageError, OSError (also from the removed page).
        """
        if number in self._cached:
            self._cached.move_to_end(number)
            self._hits += 1
            return self._cached[number].body
        body = self._pages.read_page(number)
        self._make_room()
        self._cached[number] = CachedPage(body, changed=False)
        self._misses += 1
        return body

    def write(self, number: int, body: bytes | bytearray) -> None:
        """Replace the body of a page in memory.

        Functional: The file gets the change later. A wrong call is refused now.
        Technical: Keeps a copy of the body as changed; does not read this page from the file.
        Errors: PageNumberError, BodySizeError, OSError (the removed page cannot be written).
        """
        self._pages.check_write(number, body)
        if number not in self._cached:
            self._make_room()
        self._cached[number] = CachedPage(bytes(body), changed=True)
        self._cached.move_to_end(number)

    def add(self, body: bytes | bytearray) -> int:
        """Append a new page to the file, keep it in memory, and give its number.

        Functional: When the old page cannot be saved, no new page is made.
        Technical: Makes room first, then adds the page to the file at once.
        Errors: BodySizeError, DatabaseFullError, OSError.
        """
        self._make_room()
        number = self._pages.add_page(body)
        self._cached[number] = CachedPage(bytes(body), changed=False)
        return number

    def flush(self) -> None:
        """Write all changed pages to the file and send them to the disk.

        Functional: A page that was not written stays marked as changed.
        Technical: Writes in page number order, then always calls `sync`.
        Errors: OSError (a page cannot be written, or the disk cannot be reached).
        """
        for number in sorted(self._cached):
            page = self._cached[number]
            if page.changed:
                self._pages.write_page(number, page.body)
                page.changed = False
        self._pages.sync()
