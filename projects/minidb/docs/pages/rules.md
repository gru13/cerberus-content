# Pages: rules that must always be true

Correct code follows every rule here, on every call. When something looks wrong, ask which rule it breaks.

## The file

1. **The file has only whole pages.** Its size is always a multiple of 4096.
2. **Page `n` starts at byte `n * 4096`.** Pages never move.
3. **Page 0 is the file header.** `read_page` and `write_page` refuse it.
4. **The page numbers you can use are 1 to `page_count - 1`.** With a page count of 3, they are 1 and 2.
5. **A new page gets the next number.** `add_page` returns the old page count, then the count grows by 1.
6. **`create` never changes a file that exists.**
7. **A file has at most 1,048,576 pages** (2^20), page 0 included.

## One page

8. **The checksum covers everything after it:** the page number and the whole body.
9. **Each page stores its own number,** and it equals the place of the page in the file.
10. **You never get damaged data.** `read_page` returns a correct body or raises an error. It never
    returns bytes that failed a check.
11. **What you write is what you read.** After `write_page(n, body)`, `read_page(n)` gives the same bytes.

## Slots

12. **A slot number never changes.** After an insert, a delete, a replace or a compaction, every other row
    still has its slot number.
13. **A slot always points at its own row.** When a row moves, its slot gets the new offset.
14. **A deleted slot is `0, 0` and stays in the list.** Reading it raises `SlotEmptyError`.
15. **An empty row is not a deleted row.** An empty row has length 0, but its offset is not 0.
16. **A new row uses the lowest deleted slot.** Only when there is none does the list grow.
17. **The slots you can use are 0 to `count - 1`.** Any other number raises `SlotNumberError`, also a
    negative one.

## Space

```
| count | start | slots -> | ....... free ....... | <- rows |
```

18. **The slot list never passes the start of the rows.** They can touch.
19. **No row begins before the rows start or ends after byte 4088.**
20. **Two rows never share a byte.**
21. **A row has at most 4080 bytes.** That is 4088, minus 4 for the start and 4 for one slot.
22. **`free_bytes` tells the truth.** It is the length of the longest row that `insert` accepts now. When it
    is 0, no row with 1 byte or more fits.
23. **Holes count as free space.** An insert fails only when all the free bytes together are not enough.
24. **For `replace`, the space of the old row counts as free too.**

## Changes

25. **A refused call changes nothing.** If a call raises one of the `minidb` errors, the page and the file
    are the same as before the call.
26. **A change touches one row only.** The bytes that you read from every other slot stay the same.
27. **You always get a copy.** Changing the page later does not change a row or a body that you already have.
28. **Every `minidb` error has a fixed `code`,** such as `pages.page.full`. The details give the numbers.

## What this part does not promise

- After a crash or a full disk in the middle of a write, the file can be damaged. The checks find this,
  but they cannot repair it. A later part adds recovery.
- Changes are safe on the disk only after `sync`.
