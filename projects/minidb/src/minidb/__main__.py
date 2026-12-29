"""Intent: Show the storage layers of minidb in a short demo."""

from pathlib import Path
from tempfile import TemporaryDirectory

from minidb.cache.page_cache import PageCache
from minidb.pages.errors import DamagedPageError
from minidb.pages.page_file import BODY_BYTES, PAGE_BYTES, PageFile
from minidb.pages.row_page import RowPage

# ==================== HELPERS ====================


def _show_pages() -> None:
    """Store rows in a page, read them again, then damage the page.

    Functional: Prints the rows, the free bytes, and the error for the damaged page.
    Technical: Works in a temporary directory that is removed at the end.
    Errors: DatabaseOpenError when the temporary file cannot be used.
    """
    with TemporaryDirectory() as directory:
        path = Path(directory) / "demo.minidb"
        page = RowPage()
        for row in (b"apple", b"banana", b"cherry"):
            page.insert(row)
        with PageFile.create(path) as pages:
            number = pages.add_page(page.to_bytes())

        with PageFile.open(path) as pages:
            stored = RowPage.from_bytes(pages.read_page(number))
            for slot, row in stored.rows():
                print(f"slot {slot}: {row.decode()}")
            print(f"free bytes: {stored.free_bytes}")

        data = bytearray(path.read_bytes())
        data[number * PAGE_BYTES + 100] ^= 0xFF
        path.write_bytes(data)
        with PageFile.open(path) as pages:
            try:
                pages.read_page(number)
            except DamagedPageError as error:
                print(f"{error.code}: {error}")


def _show_cache() -> None:
    """Use 3 pages through a cache that holds 2.

    Functional: Prints the hits, the misses, and the page numbers in memory.
    Technical: Adds 3 pages, reads 3 times, writes 1 time, then flushes.
    Errors: DatabaseOpenError when the temporary file cannot be used.
    """
    with TemporaryDirectory() as directory, PageFile.create(Path(directory) / "db") as pages:
        cache = PageCache(pages, 2)
        for _ in range(3):
            cache.add(bytes(BODY_BYTES))
        cache.read(3)
        cache.read(1)
        cache.read(3)
        cache.write(2, b"x" * BODY_BYTES)
        cache.flush()
        print(f"cache hits: {cache.hits}")
        print(f"cache misses: {cache.misses}")
        print(f"pages in memory: {cache.numbers}")


# ==================== CORE ====================


# :::app:::
def main() -> None:
    """Run the demo of the pages, then the demo of the cache."""
    _show_pages()
    _show_cache()


if __name__ == "__main__":
    main()
