# Pages: how it works

`minidb` is a small database. It keeps rows in one file, like SQLite does. This part, **pages**,
is the bottom layer. It answers one question: how do we store rows in a file and get them back safely?

It knows nothing about tables or SQL. To this layer, a row is only some bytes, such as `b"Asha"`.

Think of a notebook. The file is the notebook, a page is one numbered sheet, and a row is one line
on a sheet.

| Part | Its job | Code |
|---|---|---|
| Page file | Cuts one file into numbered pages of 4096 bytes | `PageFile` in `src/minidb/pages/page_file.py` |
| Row page | Keeps many rows inside one page | `RowPage` in `src/minidb/pages/row_page.py` |
| Errors | One error class for each problem | `src/minidb/pages/errors.py` |

`PageFile` never looks at the rows. `RowPage` never touches the file. They meet at the **page body**:
4088 bytes that one gives to the other.

## The file is a list of pages

Every page has the same size, so the place of a page is a multiplication:

```
byte 0          4096         8192         12288
| page 0      | page 1     | page 2     |
| file header | your data  | your data  |
```

Page 2 starts at byte `2 * 4096 = 8192`. It works like an array in C, where the address of `a[2]` is
the start plus 2 times the size of one element.

Page 0 describes the file itself: the word `MINIDB`, the version of the format, and the page size.
When you open a file, `minidb` checks page 0 first. A photo or a text file is refused there.

## One page: 8 bytes of safety, then the body

```
byte 0          4             8                                4096
| checksum     | page number | body (4088 bytes)              |
```

- The **checksum** is a number calculated from all the bytes after it. When a page is read, the
  number is calculated again. If the two differ, the bytes on the disk were damaged.
- The **page number** says which page this is. A page can be undamaged but in the wrong place. The
  checksum is then correct, and only the number shows the mistake.

## Inside the body: a slot list and the rows

Rows have different lengths, so we cannot find row 1 with a multiplication. The body starts with a
small list that says where each row is. One entry of the list is a **slot**. In C it would be:

```c
struct Slot { uint16_t offset; uint16_t length; };
```

This is a body with two rows, `Asha` and `Ravi K`:

```
byte 0       2            4          8          12             4078     4084   4088
| count = 2 | start=4078 | 4084, 4  | 4078, 6  | ... free ... | Ravi K | Asha |
                           slot 0     slot 1
```

- `count` is the number of slots.
- `start` is where the row area begins. No row begins before it.
- Slot 0 says: go to byte 4084 and take 4 bytes. That gives `Asha`.

These offsets count from the start of the body, not from the start of the page.

The slots grow from the left and the rows grow from the right. They share the free space between them,
so a page can hold many short rows or a few long ones.

## Delete leaves a hole

Deleting `Asha` sets its slot to `0, 0`. The slot stays in the list. The 4 bytes of the row become a hole:

```
| count = 2 | start=4078 | 0, 0     | 4078, 6  | ... free ... | Ravi K | hole |
                           slot 0     slot 1
```

The next insert uses slot 0 again, because it is the lowest deleted slot.

## Compaction joins the holes

After many deletes, the free space can be in small pieces. A new row needs its bytes side by side. When
the free part in the middle is too small, the page moves its rows together at the end:

```
before: | 0, 0     | 4078, 6  | ... free ... | Ravi K | hole |
after:  | 0, 0     | 4082, 6  | ... free ........... | Ravi K |
          slot 0     slot 1
```

`Ravi K` moved from byte 4078 to byte 4082, and slot 1 now says 4082. It is still **slot 1**. Other code
can remember "page 7, slot 1" and does not need to know that the row moved. It is like a pointer to a
pointer in C: others keep the address of the slot, and only the slot knows where the row is.

## Written is not yet safe on the disk

`add_page` and `write_page` give the bytes to Python and the operating system, which can keep them in
memory for a while. `sync` tells them to put everything on the disk now.

This part has no recovery after a crash. A later part adds it.

## Read next

1. [Follow one row](follow-one-row.md): one example, step by step through the code.
2. [Rules that must always be true](rules.md): what correct code always does.
