"""Intent: Define the errors of the page storage layer."""

from minidb.errors import MiniDbError


class DatabaseOpenError(MiniDbError):
    """The operating system cannot create or open the file."""

    code = "pages.open.failed"
    message = "The database file cannot be opened."


class DamagedFileError(MiniDbError):
    """The file as a whole is not a correct database."""

    code = "pages.file.damaged"
    message = "The database file is damaged."


class DamagedPageError(MiniDbError):
    """The bytes of one page are not correct."""

    code = "pages.page.damaged"
    message = "A page is damaged."


class PageNumberError(MiniDbError):
    """The caller gives a page number that it cannot use."""

    code = "pages.page.number"
    message = "The page number is not in the permitted range."


class BodySizeError(MiniDbError):
    """A page body does not have the exact size."""

    code = "pages.body.size"
    message = "The page body has the wrong size."


class DatabaseFullError(MiniDbError):
    """The file has the maximum number of pages."""

    code = "pages.file.full"
    message = "The database file is full."


class RowTooLongError(MiniDbError):
    """The row can never fit in a page."""

    code = "pages.row.too_long"
    message = "The row is too long for a page."


class PageFullError(MiniDbError):
    """The row does not fit in this page now."""

    code = "pages.page.full"
    message = "The page does not have space for the row."


class SlotNumberError(MiniDbError):
    """The slot number is outside the slot list."""

    code = "pages.slot.number"
    message = "The slot number is not in the slot list."


class SlotEmptyError(MiniDbError):
    """The slot holds no row, because the row was deleted."""

    code = "pages.slot.empty"
    message = "The slot has no row."
