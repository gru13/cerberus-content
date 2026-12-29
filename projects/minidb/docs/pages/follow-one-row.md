# Pages: follow one row

We store `Asha` in a new database file, close the file, open it again, and read `Asha` back.
Keep the code open next to this page.

```python
from pathlib import Path

from minidb.pages.page_file import PageFile
from minidb.pages.row_page import RowPage

path = Path("people.minidb")

page = RowPage()                              # step 1
slot = page.insert(b"Asha")                   # step 2

with PageFile.create(path) as pages:          # step 3
    number = pages.add_page(page.to_bytes())  # step 4
    pages.sync()                              # step 5

with PageFile.open(path) as pages:            # step 6
    body = pages.read_page(number)            # step 7

print(RowPage.from_bytes(body).read(slot))    # step 8: b'Asha'
```

Steps 1, 2 and 8 are in `src/minidb/pages/row_page.py`. The others are in
`src/minidb/pages/page_file.py`.

## Step 1: make an empty page

`RowPage()` makes a body of 4088 zero bytes in memory. Then it writes the two numbers at the start:

```
| count = 0 | start = 4088 | ............ free ............ |
```

The row area starts at 4088, which is the end of the body. So it is empty.

## Step 2: insert the row

`insert(b"Asha")` first **checks**, and changes nothing yet:

1. Is the row too long for any page? 4 bytes is fine; the maximum is 4080.
2. Which slot? No slot is deleted, so it is a new one: slot 0. A new slot costs 4 bytes.
3. Does it fit? It needs 4 bytes for the row and 4 for the slot. The page has 4084 unused bytes.

Then `_place` makes the **change**:

```
offset = 4088 - 4 = 4084

| count = 1 | start = 4084 | 4084, 4  | ......... free ......... | Asha |
                             slot 0
```

`insert` returns the slot number, `0`. The caller keeps it to find the row later.

## Step 3: create the file

`PageFile.create` makes a new file and writes page 0, the file header. If the file exists already, it
raises `DatabaseOpenError` and does not touch the file. The file now has 1 page, so it is 4096 bytes long.

## Step 4: add the page to the file

`page.to_bytes()` gives a copy of the 4088 bytes. `add_page` checks the size of the body and that the
file is not full. The file has 1 page, so the new page gets number 1.

`_pack_page` puts the page number in front of the body, calculates the checksum of both, and puts that
in front:

```
| checksum | 1 | body with Asha |
  4 bytes   4    4088 bytes       = 4096 bytes
```

`_write` jumps to byte `1 * 4096` and writes the page. The file is now 8192 bytes long, and `add_page`
returns `1`.

## Step 5: make it durable

`sync` sends the bytes to the disk. The `with` block then closes the file.

`Asha` now has an address: **page 1, slot 0**.

## Step 6: open the file again

`PageFile.open` calls `_check_file`. It checks that the file has only whole pages, and that page 0 has the
right word, version and page size. `8192 / 4096 = 2`, so the page count is 2.

## Step 7: read the page

`read_page(1)` checks that page 1 exists. Page 0 is not allowed here, because it is the file header. Then
`_read_body` jumps to byte 4096, reads 4096 bytes, and checks three things in this order:

1. Did we get all 4096 bytes?
2. Is the checksum correct?
3. Is the stored page number 1?

Only then does it return the body, without the 8 bytes in front.

## Step 8: find the row

`RowPage.from_bytes` checks that the slot list makes sense, for example that no row goes past the end of
the page. Then it copies the body.

`read(0)` looks at slot 0, finds `4084, 4`, and copies bytes 4084 to 4087. That is `Asha`.

```
slot 0 ──> offset 4084, length 4 ──> A s h a
```

## Go on: change the page

Start again from the page in memory and make these calls. The table shows the slots after each one.

| Call | Slot 0 | Slot 1 | Rows start | What happened |
|---|---|---|---|---|
| `insert(b"Asha")` | 4084, 4 | | 4084 | First row |
| `insert(b"Ravi K")` | 4084, 4 | 4078, 6 | 4078 | `4084 - 6 = 4078` |
| `delete(0)` | 0, 0 | 4078, 6 | 4078 | `Asha` is gone; slot 0 stays in the list |
| `insert(b"Meera")` | 4073, 5 | 4078, 6 | 4073 | Uses slot 0 again |
| `replace(1, b"Ravi")` | 4073, 5 | 4078, 4 | 4073 | Shorter, so it stays in the same place |
| `replace(1, b"Ravi Kumar")` | 4073, 5 | 4063, 10 | 4063 | Longer, so it gets a new place |

There was no compaction here, because the free part in the middle was always large enough.

## Read next

[Rules that must always be true](rules.md)
