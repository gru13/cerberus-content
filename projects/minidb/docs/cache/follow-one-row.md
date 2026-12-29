# Page cache: follow one row

A file has three pages, and page 1 holds the row `Asha`. We add the row `Ravi K` to page 1 through a cache with
space for **2** pages. Then we watch how the change gets to the file.

```python
from pathlib import Path

from minidb.cache.page_cache import PageCache
from minidb.pages.page_file import PageFile
from minidb.pages.row_page import RowPage

first = RowPage()
first.insert(b"Asha")

with PageFile.create(Path("people.minidb")) as pages:
    pages.add_page(first.to_bytes())        # page 1
    pages.add_page(RowPage().to_bytes())    # page 2
    pages.add_page(RowPage().to_bytes())    # page 3

    cache = PageCache(pages, 2)
    page = RowPage.from_bytes(cache.read(1))    # step 1
    slot = page.insert(b"Ravi K")               # step 2
    cache.write(1, page.to_bytes())             # step 3
    cache.read(2)                               # step 4
    cache.read(3)                               # step 5
    again = RowPage.from_bytes(cache.read(1))   # step 6
    print(again.read(slot))                     # b'Ravi K'
    cache.flush()                               # step 7
```

The cache steps are in `src/minidb/cache/page_cache.py`. In the pictures, `*` means "changed": the file does not
have this body yet. The oldest use is on the left.

## Step 1: read page 1

`read(1)` looks in memory. Page 1 is not there, so this is a **miss**. The cache asks `PageFile.read_page(1)`,
which also checks the page. There is space, so the cache keeps the page.

```
cache: | 1 |         hits 0, misses 1
```

## Step 2: change our own copy

`page` is our own `RowPage`. `insert` puts `Ravi K` in slot 1 of that copy. The cache and the file do not know
about it yet.

## Step 3: write page 1

`write(1, ...)` first asks `PageFile.check_write`: does page 1 exist, and is the body 4088 bytes long? Both are
true. The new body replaces the old one in memory, with the mark.

```
cache: | 1* |        page 1 has Asha and Ravi K
file:                page 1 has only Asha
```

## Step 4: read page 2

A miss again. There is still space for one more page.

```
cache: | 1* | 2 |    hits 0, misses 2
```

## Step 5: read page 3

A miss, and now the cache is full. `read` gets page 3 from the file and calls `_make_room`:

1. The least recently used page is page 1.
2. Page 1 is changed, so `_make_room` writes it to the file with `PageFile.write_page`.
3. Then it removes page 1 from memory.

```
cache: | 2 | 3 |     hits 0, misses 3
file:                page 1 has Asha and Ravi K
```

## Step 6: read page 1 again

Page 1 is not in memory any more, so this is a miss. Page 2 is the oldest now. It has no mark, so it leaves
without a write. The file gives page 1 with both rows, and slot 1 holds `Ravi K`.

```
cache: | 3 | 1 |     hits 0, misses 4
```

## Step 7: flush

`flush` looks for changed pages. There is none, so it writes no page. It always calls `PageFile.sync`, which
puts everything on the disk.

## The same work with a larger cache

With space for 3 pages, page 1 never has to leave. Step 6 is then a **hit**, and step 7 is where the change
goes to the file:

| Cache size | Hits | Misses | When page 1 goes to the file |
|---|---|---|---|
| 2 | 0 | 4 | Step 5, when it leaves the cache |
| 3 | 1 | 3 | Step 7, in `flush` |

The row that we read in step 6 is the same in both cases. A cache changes the speed and never the answer.

## Read next

[Rules that must always be true](rules.md)
