"""Custom exception hierarchy for the library management system."""


class LibraryError(Exception):
    """Base class for all library-domain errors."""


class BookNotFoundError(LibraryError):
    """Raised when a book ISBN is not in the catalogue."""


class BookUnavailableError(LibraryError):
    """Raised when no copy of a book is available."""


class MemberNotFoundError(LibraryError):
    """Raised when a member ID is not registered."""


class LoanLimitError(LibraryError):
    """Raised when a member cannot borrow more books."""
