# minidb

A small teaching database in plain Python. It uses only the standard library.

Two parts exist now:

1. **Pages** store blocks of bytes in one file and keep rows of different lengths in such a block.
2. **The page cache** keeps recently used pages in memory.

There are no tables, no queries, and no crash recovery yet.

## Learn how it works

Read the three documents of a part from left to right. Start with the pages.

| Part | The parts, with pictures | One example, step by step | What correct code always does |
|---|---|---|---|
| Pages | [How it works](docs/pages/how-it-works.md) | [Follow one row](docs/pages/follow-one-row.md) | [Rules](docs/pages/rules.md) |
| Page cache | [How it works](docs/cache/how-it-works.md) | [Follow one row](docs/cache/follow-one-row.md) | [Rules](docs/cache/rules.md) |

The sections below are the exact byte format, for reference.

## File layout

All numbers are unsigned and little-endian. The file is a list of pages of 4096 bytes.

Each page:

| Offset | Bytes | Field |
|---|---|---|
| 0 | 4 | Checksum: CRC-32 of all bytes after this field |
| 4 | 4 | Page number; finds a page that is in the wrong place |
| 8 | 4088 | Body |

Page 0 is the file header. Its body:

| Offset | Bytes | Field |
|---|---|---|
| 0 | 8 | Magic: `MINIDB` and two zero bytes |
| 8 | 2 | Format version: 1 |
| 10 | 2 | Page size: 4096 |
| 12 | 4076 | Zero |

A file has at most 2^20 pages, page 0 included.

## Row page layout

A row page is a page body. Offsets count from the start of the body.

| Offset | Bytes | Field |
|---|---|---|
| 0 | 2 | Slot count |
| 2 | 2 | Rows start: no row begins before this offset |
| 4 | 4 for each slot | Slot list; it grows up |
| after the slots | any | Free space |
| rows start | to the end | Rows; they grow down from the end |

Each slot:

| Offset | Bytes | Field |
|---|---|---|
| 0 | 2 | Row offset; 0 means that the row was deleted |
| 2 | 2 | Row length; 0 for a deleted slot or an empty row |

A row has at most 4080 bytes. A slot number never changes. A new row uses the lowest deleted slot.
When the free space is in pieces, the page moves its rows together.

## Files

| File | What it does |
|---|---|
| `src/minidb/errors.py` | The base error |
| `src/minidb/pages/errors.py` | The errors of the page layer |
| `src/minidb/pages/page_file.py` | `PageFile`: numbered pages in one file |
| `src/minidb/pages/row_page.py` | `RowPage`: rows in one page body |
| `src/minidb/cache/errors.py` | The errors of the page cache |
| `src/minidb/cache/page_cache.py` | `PageCache`: recently used pages in memory |
| `src/minidb/__main__.py` | A short demo |
| `tests/` | The tests |
| `docs/` | How each part works |

## Run it

Use the task `run-project` to run the demo and `run-tests` to run the tests.
