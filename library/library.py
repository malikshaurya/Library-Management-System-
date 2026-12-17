"""Library service class applying all business rules."""
from datetime import date, timedelta

from library.book import Book
from library.exceptions import (
    BookNotFoundError,
    BookUnavailableError,
    LibraryError,
    LoanLimitError,
    MemberNotFoundError,
)
from library.loan import LOAN_DAYS, Loan
from library.member import Member
from library.storage import CsvStorage


class Library:
    """Catalogue, members and loans with all business rules."""

    def __init__(self, storage: CsvStorage) -> None:
        """Create an empty library backed by the given storage.

        Args:
            storage: CSV storage used by load() and save().
        """
        self.books: dict[str, Book] = {}
        self.members: dict[str, Member] = {}
        self.loans: dict[str, Loan] = {}
        self.storage = storage

    def load(self) -> None:
        """Load all three CSV files and rebuild member active loans."""
        self.books = {}
        for book in self.storage.load_books():
            self.books[book.isbn] = book
        self.members = {}
        for member in self.storage.load_members():
            member.active_loans = []
            self.members[member.member_id] = member
        self.loans = {}
        for loan in self.storage.load_loans():
            self.loans[loan.loan_id] = loan
        for loan in self.loans.values():
            if loan.is_returned():
                continue
            member = self.members.get(loan.member_id)
            if member is not None:
                member.active_loans.append(loan.loan_id)

    def save(self) -> None:
        """Write books, members and loans back to CSV storage."""
        self.storage.save_books(list(self.books.values()))
        self.storage.save_members(list(self.members.values()))
        self.storage.save_loans(list(self.loans.values()))

    def add_book(self, book: Book) -> None:
        """Add a book to the catalogue.

        Args:
            book: Book to add.

        Raises:
            ValueError: If a book with the same ISBN already exists.
        """
        if book.isbn in self.books:
            raise ValueError(
                f"Book with ISBN {book.isbn} already exists."
            )
        self.books[book.isbn] = book

    def remove_book(self, isbn: str) -> None:
        """Remove a book that has no copies on loan.

        Args:
            isbn: ISBN of the book to remove.

        Raises:
            BookNotFoundError: If the ISBN is not in the catalogue.
            BookUnavailableError: If any copies are currently on loan.
        """
        book = self.find_book(isbn)
        if book.copies_available < book.copies_total:
            raise BookUnavailableError(
                f"Cannot remove '{book.title}': copies are on loan."
            )
        del self.books[isbn]

    def find_book(self, isbn: str) -> Book:
        """Return the book with the given ISBN.

        Args:
            isbn: ISBN to look up.

        Raises:
            BookNotFoundError: If the ISBN is not in the catalogue.
        """
        try:
            return self.books[isbn]
        except KeyError:
            raise BookNotFoundError(
                f"No book with ISBN {isbn}."
            ) from None

    def search_books(self, query: str) -> list[Book]:
        """Return books whose title, author or genre match query.

        Args:
            query: Case-insensitive search text.
        """
        matches: list[Book] = []
        for book in self.books.values():
            if book.matches(query):
                matches.append(book)
        return matches

    def register_member(self, name: str, email: str) -> Member:
        """Create a member with the next sequential M### ID.

        Args:
            name: Member's full name.
            email: Member's email address.

        Returns:
            The newly registered Member.

        Raises:
            ValueError: If name or email fails Member validation.
        """
        next_number = 1
        for member_id in self.members:
            suffix = member_id[1:]
            if member_id.startswith("M") and suffix.isdigit():
                next_number = max(next_number, int(suffix) + 1)
        member = Member(f"M{next_number:03d}", name, email)
        self.members[member.member_id] = member
        return member

    def find_member(self, member_id: str) -> Member:
        """Return the member with the given ID.

        Args:
            member_id: Member ID to look up.

        Raises:
            MemberNotFoundError: If the ID is not registered.
        """
        try:
            return self.members[member_id]
        except KeyError:
            raise MemberNotFoundError(
                f"No member with ID {member_id}."
            ) from None

    def borrow_book(
        self,
        member_id: str,
        isbn: str,
        today: date | None = None,
    ) -> Loan:
        """Lend one copy to a member after checking every rule.

        All checks run before any data is changed.

        Args:
            member_id: Borrowing member's ID.
            isbn: ISBN of the book to lend.
            today: Borrow date; defaults to the real current date.

        Returns:
            The created Loan.

        Raises:
            MemberNotFoundError: If the member ID is unknown.
            BookNotFoundError: If the ISBN is unknown.
            LoanLimitError: If the member is inactive or at the limit.
            BookUnavailableError: If no copies are available.
        """
        member = self.find_member(member_id)
        book = self.find_book(isbn)
        if not member.can_borrow():
            if not member.active:
                raise LoanLimitError(
                    f"Member {member.member_id} is inactive and "
                    "cannot borrow."
                )
            raise LoanLimitError(
                f"{member.member_id} has reached the "
                f"{member.max_loans}-loan limit."
            )
        if not book.is_available():
            raise BookUnavailableError(
                f"No copies of {book.title} available."
            )
        if today is None:
            today = date.today()
        loan_id = self._next_loan_id()
        loan = Loan(
            loan_id,
            isbn,
            member_id,
            today,
            today + timedelta(days=LOAN_DAYS),
        )
        book.check_out()
        member.add_loan(loan.loan_id)
        self.loans[loan.loan_id] = loan
        return loan

    def _next_loan_id(self) -> str:
        """Return the next L#### loan ID based on existing loans."""
        next_number = 1
        for loan_id in self.loans:
            suffix = loan_id[1:]
            if loan_id.startswith("L") and suffix.isdigit():
                next_number = max(next_number, int(suffix) + 1)
        return f"L{next_number:04d}"

    def return_book(
        self,
        loan_id: str,
        today: date | None = None,
    ) -> float:
        """Return a loan, restoring the copy and returning its fine.

        Args:
            loan_id: Loan to return.
            today: Return date; defaults to the real current date.

        Returns:
            Fine owed in euros.

        Raises:
            LibraryError: If the loan is missing or already returned.
            BookNotFoundError: If the loan's book is missing.
            MemberNotFoundError: If the loan's member is missing.
        """
        try:
            loan = self.loans[loan_id]
        except KeyError:
            raise LibraryError(
                f"Loan not found: {loan_id}."
            ) from None
        if loan.is_returned():
            raise LibraryError("Loan already returned.")
        book = self.find_book(loan.isbn)
        member = self.find_member(loan.member_id)
        if today is None:
            today = date.today()
        loan.mark_returned(today)
        book.return_copy()
        member.remove_loan(loan.loan_id)
        return loan.calculate_fine(today)

    def member_loans(self, member_id: str) -> list[Loan]:
        """Return a member's open loans.

        Args:
            member_id: Member ID to inspect.

        Raises:
            MemberNotFoundError: If the member ID is unknown.
        """
        member = self.find_member(member_id)
        open_loans: list[Loan] = []
        for loan_id in member.active_loans:
            loan = self.loans.get(loan_id)
            if loan is not None:
                open_loans.append(loan)
        return open_loans

    def list_overdue(
        self,
        today: date | None = None,
    ) -> list[tuple[Loan, float]]:
        """Return (loan, fine) pairs for all overdue open loans.

        Args:
            today: Reference date; defaults to the real current date.
        """
        if today is None:
            today = date.today()
        overdue: list[tuple[Loan, float]] = []
        for loan in self.loans.values():
            if loan.is_overdue(today):
                overdue.append((loan, loan.calculate_fine(today)))
        return overdue
