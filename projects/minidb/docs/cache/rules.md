# Page cache: rules that must always be true

Correct code follows every rule here, on every call. When something looks wrong, ask which rule it breaks.
The [rules of the pages](../pages/rules.md) stay true below the cache.

## The answer

1. **A cache changes the speed and never the answer.** A program gets the same bodies with a cache of 1 page and
   with a cache of 1000 pages.
2. **A read gives the last body written.** It does not matter if that body is in memory or in the file.
3. **The cache keeps its own copy.** When you change your `bytearray` after `write` or `add`, the cached page
   stays the same.

## Size and order

4. **The cache never holds more pages than its maximum.** It can hold exactly the maximum.
5. **The maximum is 1 or more.** A smaller one raises `CacheSizeError`.
6. **Every use makes a page the newest:** a read, a write and an add.
7. **The page that leaves is the least recently used one.**
8. **A page leaves only when another page needs its space.** Reading or writing a page that is already in memory
   removes nothing.
9. **Each page is in the cache at most once.**

## Changed pages

10. **A page is marked as changed when the file does not have its body yet.** `write` sets the mark.
11. **A changed page is written to the file before it leaves memory.**
12. **The mark goes away only after the write to the file succeeded.**
13. **A page without the mark is not written.** It is the same in the file already.
14. **After `flush`, the file has every change.** No page has the mark, and all pages stay in memory.
15. **`flush` always calls `sync`,** also when no page is changed. It writes pages in the order of their numbers.

## Counting

16. **Each successful read counts once:** as a hit when the page was in memory, otherwise as a miss.
17. **`write`, `add` and `flush` do not change the counts.**

## Errors

18. **A wrong call is refused at once.** `write` checks the page number and the body size before it changes
    anything. The error does not come later from another call.
19. **A damaged page is never kept in memory.**
20. **A failed write to the file loses nothing.** If the page that must leave cannot be written, it stays in
    memory with its mark. The call raises the error, and you can try again.
21. **A refused `read` or `write` changes nothing:** not the pages in memory, not their order, not the counts.
22. **When `add` fails, there is no new page.** It can still have saved and removed the oldest page to make room.
    No change is lost by that.

## What this part does not promise

- A change that is only in memory is lost when the program stops before `flush`. A later part adds a log for this.
- The cache does not close the file. Call `flush` first, then close the `PageFile`.
- Only one cache may use a file at a time. Two caches do not see each other's changes.
