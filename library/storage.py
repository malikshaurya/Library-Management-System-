"""CSV storage for books, members and loans."""
import csv
import os
import warnings
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import TypeVar

from library.book import Book
from library.loan import Loan
from library.member import Member

T = TypeVar("T")

BOOK_FIELDS = [
    "isbn", "title", "author", "year", "genre",
    "copies_total", "copies_available",
]
MEMBER_FIELDS = ["member_id", "name", "email", "active"]
LOAN_FIELDS = [
    "loan_id", "isbn", "member_id",
    "borrow_date", "due_date", "return_date",
]


class CsvStorage:
    """Read and write library data as CSV files."""

    def __init__(self, data_dir: str | Path = "data") -> None:
        """Store the CSV file paths under data_dir.

        Args:
            data_dir: Folder holding books.csv, members.csv and loans.csv.
        """
        self.data_dir = Path(data_dir)
        self.books_path = self.data_dir / "books.csv"
        self.members_path = self.data_dir / "members.csv"
        self.loans_path = self.data_dir / "loans.csv"

    def load_books(self) -> list[Book]:
        """Load all valid books from books.csv."""
        return self._read(self.books_path, Book.from_row)

    def save_books(self, books: Iterable[Book]) -> None:
        """Write books to books.csv atomically."""
        rows = [book.to_row() for book in books]
        self._write(self.books_path, BOOK_FIELDS, rows)

    def load_members(self) -> list[Member]:
        """Load all valid members from members.csv."""
        return self._read(self.members_path, Member.from_row)

    def save_members(self, members: Iterable[Member]) -> None:
        """Write members to members.csv atomically."""
        rows = [member.to_row() for member in members]
        self._write(self.members_path, MEMBER_FIELDS, rows)

    def load_loans(self) -> list[Loan]:
        """Load all valid loans from loans.csv."""
        return self._read(self.loans_path, Loan.from_row)

    def save_loans(self, loans: Iterable[Loan]) -> None:
        """Write loans to loans.csv atomically."""
        rows = [loan.to_row() for loan in loans]
        self._write(self.loans_path, LOAN_FIELDS, rows)

    def _read(
        self,
        path: Path,
        factory: Callable[[dict[str, str]], T],
    ) -> list[T]:
        """Read rows with factory, skipping bad rows with a warning.

        Args:
            path: CSV file to read.
            factory: Callable turning one CSV row into an object.

        Returns:
            List of successfully created objects; empty if file missing.
        """
        if not path.exists():
            warnings.warn(
                f"{path.name} not found; using empty data.",
                UserWarning,
                stacklevel=2,
            )
            return []
        items: list[T] = []
        try:
            with path.open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                for line_number, row in enumerate(reader, start=2):
                    try:
                        items.append(factory(row))
                    except (
                        KeyError, ValueError, TypeError, csv.Error
                    ) as exc:
                        warnings.warn(
                            f"Skipping bad row {line_number} in "
                            f"{path.name}: {exc}",
                            UserWarning,
                            stacklevel=2,
                        )
        except (OSError, csv.Error) as exc:
            warnings.warn(
                f"Could not read {path.name}: {exc}",
                UserWarning,
                stacklevel=2,
            )
        return items

    def _write(
        self,
        path: Path,
        fieldnames: list[str],
        rows: list[dict[str, str]],
    ) -> None:
        """Write rows via a .tmp file and os.replace to avoid corruption.

        Args:
            path: Destination CSV file.
            fieldnames: Column order for the CSV header.
            rows: Row dictionaries to write.
        """
        self.data_dir.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_name(path.name + ".tmp")
        try:
            with tmp_path.open(
                "w", newline="", encoding="utf-8"
            ) as handle:
                writer = csv.DictWriter(handle, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            os.replace(tmp_path, path)
        except OSError:
            if tmp_path.exists():
                tmp_path.unlink()
            raise
