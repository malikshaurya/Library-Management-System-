"""Book model for the library catalogue."""
from datetime import date

from library.exceptions import BookUnavailableError

MIN_YEAR = 1000
MAX_YEAR = date.today().year


class Book:
    """One title in the library catalogue."""

    def __init__(
        self,
        isbn: str,
        title: str,
        author: str,
        year: int,
        genre: str,
        copies_total: int,
        copies_available: int | None = None,
    ) -> None:
        """Create a book and validate its copies and publication year.

        Args:
            isbn: Unique ISBN string.
            title: Book title.
            author: Author name.
            year: Publication year between MIN_YEAR and MAX_YEAR.
            genre: Genre used for searching.
            copies_total: Total copies owned, at least 1.
            copies_available: Copies on the shelf; defaults to copies_total.

        Raises:
            ValueError: If copies or year are outside valid bounds.
        """
        if copies_total < 1:
            raise ValueError("Total copies must be at least 1.")
        if copies_available is None:
            copies_available = copies_total
        if not 0 <= copies_available <= copies_total:
            raise ValueError(
                "Available copies must be between 0 and total copies."
            )
        if not MIN_YEAR <= year <= MAX_YEAR:
            raise ValueError(
                f"Year must be between {MIN_YEAR} and {MAX_YEAR}."
            )
        self.isbn = isbn
        self.title = title
        self.author = author
        self.year = year
        self.genre = genre
        self.copies_total = copies_total
        self.copies_available = copies_available

    def is_available(self) -> bool:
        """Return True if at least one copy is on the shelf."""
        return self.copies_available > 0

    def check_out(self) -> None:
        """Take one copy off the shelf.

        Raises:
            BookUnavailableError: If no copies are available.
        """
        if not self.is_available():
            raise BookUnavailableError(
                f"No copies of {self.title} available."
            )
        self.copies_available -= 1

    def return_copy(self) -> None:
        """Put one returned copy back on the shelf.

        Raises:
            ValueError: If availability would exceed total copies.
        """
        if self.copies_available >= self.copies_total:
            raise ValueError("All copies are already available.")
        self.copies_available += 1

    def matches(self, query: str) -> bool:
        """Return True if query appears in title, author or genre."""
        needle = query.strip().lower()
        return (
            needle in self.title.lower()
            or needle in self.author.lower()
            or needle in self.genre.lower()
        )

    def to_row(self) -> dict[str, str]:
        """Return the book as a CSV-ready dictionary of strings."""
        return {
            "isbn": self.isbn,
            "title": self.title,
            "author": self.author,
            "year": str(self.year),
            "genre": self.genre,
            "copies_total": str(self.copies_total),
            "copies_available": str(self.copies_available),
        }

    @classmethod
    def from_row(cls, row: dict[str, str]) -> "Book":
        """Build a Book from a CSV row dictionary.

        Args:
            row: Mapping with the books.csv columns.

        Returns:
            A validated Book instance.

        Raises:
            ValueError: If numeric fields are not valid numbers.
            KeyError: If a required column is missing.
        """
        return cls(
            isbn=row["isbn"],
            title=row["title"],
            author=row["author"],
            year=int(row["year"]),
            genre=row["genre"],
            copies_total=int(row["copies_total"]),
            copies_available=int(row["copies_available"]),
        )

    def __str__(self) -> str:
        """Return a human-readable summary of the book."""
        return (
            f"{self.isbn} | {self.title} by {self.author} "
            f"({self.year}) "
            f"[{self.copies_available}/{self.copies_total} available]"
        )
