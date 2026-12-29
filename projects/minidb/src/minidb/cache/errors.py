"""Intent: Define the errors of the page cache layer."""

from minidb.errors import MiniDbError


class CacheSizeError(MiniDbError):
    """The caller asks for a cache that cannot hold one page."""

    code = "cache.size"
    message = "The cache size is too small."
