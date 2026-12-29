# Page cache: how it works

Reading from memory is much faster than reading from a disk. The **page cache** keeps recently used pages
in memory, so `minidb` reads the file less often.

Think of a desk and a cupboard. The file is the cupboard with all the sheets. The cache is your desk: it has
space for only a few sheets, but you reach those at once. When the desk is full, you put one sheet back before
you take another.

| Part | Its job | Code |
|---|---|---|
| Page cache | Keeps a fixed number of pages in memory | `PageCache` in `src/minidb/cache/page_cache.py` |
| Cached page | One page body, and a mark: changed or not | `CachedPage` in the same file |
| Errors | The error for a wrong cache size | `src/minidb/cache/errors.py` |

The cache sits on top of the page file from part 1:

```
your code ──> PageCache ──> PageFile ──> the file on the disk
              (memory)
```

The cache does not look inside a page. To the cache, a page is a number and a body of 4088 bytes.
If pages are new to you, read [Pages: how it works](../pages/how-it-works.md) first.

## Hit and miss

When you read a page, there are two cases:

- **Hit:** the page is in memory. The file is not used.
- **Miss:** the page is not in memory. The cache reads it from the file and keeps it.

`cache.hits` and `cache.misses` count them. Many hits mean that the cache does its job.

## The order: least recently used first

The cache has a maximum size, so it must choose which page to remove. It removes the page that nobody used for
the longest time. This is called **LRU**, for "least recently used". The guess is that a page you used a moment
ago is one you will need again soon.

The cache keeps its pages in order of use. This is a cache with space for 3 pages:

```
             oldest use          newest use
read 1:      | 1 |
read 2:      | 1 | 2 |
read 3:      | 1 | 2 | 3 |       full
read 1:      | 2 | 3 | 1 |       hit: page 1 moves to the end
read 4:      | 3 | 1 | 4 |       miss: page 2 leaves, page 4 comes in
```

`cache.numbers` gives this list. In Python the order comes from an `OrderedDict`. In Java, a `LinkedHashMap`
can do the same.

## Changed pages

`write` changes the page **only in memory** and marks it as changed. The file still has the old body:

```
cache:  | page 1: new body, changed |
file:   | page 1: old body          |
```

If you write the same page 100 times, the file needs only one write, with the last body. That is the second
way in which a cache saves time.

A changed page goes to the file at one of two moments:

1. **It must leave the cache.** The cache writes it to the file, then removes it.
2. **You call `flush`.** The cache writes all changed pages and calls `sync`, so they are on the disk.

A page without the mark is the same in memory and in the file. It can leave without a write.

## New pages

`add` puts a new page in the file at once, because the file gives the page its number. The cache keeps a copy
in memory, without the mark.

## Read next

1. [Follow one row](follow-one-row.md): one example, step by step through the code.
2. [Rules that must always be true](rules.md): what correct code always does.
