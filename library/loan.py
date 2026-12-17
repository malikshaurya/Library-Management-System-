"""Loan model for one borrowing record."""
from datetime import date, timedelta

LOAN_DAYS = 14
FINE_PER_DAY = 0.50
MAX_FINE = 10.00


class Loan:
    """One borrowing record linking a member and a book."""

    def __init__(
        self,
        loan_id: str,
        isbn: str,
        member_id: str,
        borrow_date: date,
        due_date: date | None = None,
        return_date: date | None = None,
    ) -> None:
        """Create a loan; due_date defaults to 14 days after borrowing.

        Args:
            loan_id: Unique ID such as L0001.
            isbn: ISBN of the borrowed book.
            member_id: ID of the borrowing member.
            borrow_date: Date the book was borrowed.
            due_date: Due date; borrow_date + LOAN_DAYS if omitted.
            return_date: Return date, or None while still on loan.
        """
        self.loan_id = loan_id
        self.isbn = isbn
        self.member_id = member_id
        self.borrow_date = borrow_date
        if due_date is None:
            due_date = borrow_date + timedelta(days=LOAN_DAYS)
        self.due_date = due_date
        self.return_date = return_date

    def is_returned(self) -> bool:
        """Return True once the book has been returned."""
        return self.return_date is not None

    def is_overdue(self, today: date | None = None) -> bool:
        """Return True if the loan is open and today is past the due date.

        Args:
            today: Reference date; defaults to the real current date.
        """
        if today is None:
            today = date.today()
        return not self.is_returned() and today > self.due_date

    def days_overdue(self, today: date | None = None) -> int:
        """Return overdue days; returned loans count to return_date.

        Args:
            today: Reference date for open loans; defaults to today.
        """
        if today is None:
            today = date.today()
        end = self.return_date if self.is_returned() else today
        return max((end - self.due_date).days, 0)

    def calculate_fine(self, today: date | None = None) -> float:
        """Return the fine owed, capped at MAX_FINE.

        Args:
            today: Reference date for open loans; defaults to today.
        """
        fine = self.days_overdue(today) * FINE_PER_DAY
        return round(min(fine, MAX_FINE), 2)

    def mark_returned(self, on: date | None = None) -> None:
        """Record the return date.

        Args:
            on: Return date; defaults to the real current date.

        Raises:
            ValueError: If the loan has already been returned.
        """
        if self.is_returned():
            raise ValueError("Loan already returned.")
        self.return_date = date.today() if on is None else on

    def to_row(self) -> dict[str, str]:
        """Return the loan as a CSV-ready dictionary of strings."""
        return {
            "loan_id": self.loan_id,
            "isbn": self.isbn,
            "member_id": self.member_id,
            "borrow_date": self.borrow_date.isoformat(),
            "due_date": self.due_date.isoformat(),
            "return_date": (
                self.return_date.isoformat()
                if self.return_date is not None
                else ""
            ),
        }

    @classmethod
    def from_row(cls, row: dict[str, str]) -> "Loan":
        """Build a Loan from a CSV row dictionary.

        Args:
            row: Mapping with the loans.csv columns.

        Returns:
            A Loan instance; an empty return_date becomes None.

        Raises:
            ValueError: If a date string is not ISO YYYY-MM-DD.
            KeyError: If a required column is missing.
        """
        return_date_text = row["return_date"].strip()
        return cls(
            loan_id=row["loan_id"],
            isbn=row["isbn"],
            member_id=row["member_id"],
            borrow_date=date.fromisoformat(row["borrow_date"]),
            due_date=date.fromisoformat(row["due_date"]),
            return_date=(
                date.fromisoformat(return_date_text)
                if return_date_text
                else None
            ),
        )

    def __str__(self) -> str:
        """Return a human-readable summary, noting overdue state."""
        text = (
            f"{self.loan_id} | {self.member_id} \u2192 {self.isbn} "
            f"| due {self.due_date.isoformat()}"
        )
        if self.is_returned():
            return f"{text} | returned {self.return_date.isoformat()}"
        if self.is_overdue():
            days = self.days_overdue()
            fine = self.calculate_fine()
            return (
                f"{text} | OVERDUE {days} days "
                f"(\u20ac{fine:.2f})"
            )
        return text
