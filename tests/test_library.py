"""Unit tests for the library management system."""
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from library.book import Book
from library.exceptions import (
    BookNotFoundError,
    BookUnavailableError,
    LibraryError,
    LoanLimitError,
    MemberNotFoundError,
)
from library.library import Library
from library.loan import Loan
from library.member import Member
from library.storage import CsvStorage
from main import ask_int


class BookTests(unittest.TestCase):
    """Tests for the Book class."""

    def setUp(self):
        """Create a sample book for each test."""
        self.book = Book(
            "9780141439518", "Pride and Prejudice", "Jane Austen",
            1813, "Classic", 3, 2,
        )

    def test_book_defaults_available_to_total(self):
        """A new book with no available count starts fully available."""
        book = Book("111", "Title", "Author", 2000, "Genre", 2)
        self.assertEqual(book.copies_available, 2)

    def test_book_rejects_invalid_values(self):
        """Copies, year and availability outside sensible bounds fail."""
        with self.assertRaises(ValueError):
            Book("1", "T", "A", 2000, "G", 0)
        with self.assertRaises(ValueError):
            Book("1", "T", "A", 999, "G", 1)
        with self.assertRaises(ValueError):
            Book("1", "T", "A", date.today().year + 1, "G", 1)
        with self.assertRaises(ValueError):
            Book("1", "T", "A", 2000, "G", 1, 2)
        with self.assertRaises(ValueError):
            Book("1", "T", "A", 2000, "G", 1, -1)

    def test_book_availability_and_checkout(self):
        """Checking out lowers availability and fails at zero copies."""
        self.assertTrue(self.book.is_available())
        self.book.check_out()
        self.assertEqual(self.book.copies_available, 1)
        self.book.check_out()
        self.assertFalse(self.book.is_available())
        with self.assertRaises(BookUnavailableError):
            self.book.check_out()

    def test_book_return_copy_and_over_total(self):
        """Returning raises availability and cannot exceed total copies."""
        self.book.return_copy()
        self.assertEqual(self.book.copies_available, 3)
        with self.assertRaises(ValueError):
            self.book.return_copy()

    def test_book_matches_title_author_genre_case_insensitive(self):
        """Search matches title, author or genre ignoring case."""
        self.assertTrue(self.book.matches("pride"))
        self.assertTrue(self.book.matches("AUSTEN"))
        self.assertTrue(self.book.matches("classic"))
        self.assertFalse(self.book.matches("orwell"))

    def test_book_to_row_and_from_row_round_trip(self):
        """CSV row conversion preserves every attribute and its type."""
        row = self.book.to_row()
        self.assertEqual(row["isbn"], "9780141439518")
        self.assertEqual(row["copies_available"], "2")
        copy = Book.from_row(row)
        self.assertEqual(copy.isbn, self.book.isbn)
        self.assertEqual(copy.title, self.book.title)
        self.assertEqual(copy.year, 1813)
        self.assertEqual(copy.copies_total, 3)
        self.assertEqual(copy.copies_available, 2)

    def test_book_str(self):
        """Book text shows catalogue details and availability."""
        self.assertEqual(
            str(self.book),
            "9780141439518 | Pride and Prejudice by Jane Austen "
            "(1813) [2/3 available]",
        )

    def test_book_unavailable_error_is_library_error(self):
        """BookUnavailableError belongs to the LibraryError hierarchy."""
        self.assertTrue(issubclass(BookUnavailableError, LibraryError))


class MemberTests(unittest.TestCase):
    """Tests for the Member class."""

    def setUp(self):
        """Create a sample member for each test."""
        self.member = Member("M001", "Alice Smith", "alice@mail.com")

    def test_member_rejects_invalid_name_and_email(self):
        """Name cannot be empty and email must contain @."""
        with self.assertRaises(ValueError):
            Member("M001", "   ", "alice@mail.com")
        with self.assertRaises(ValueError):
            Member("M001", "Alice Smith", "alice.mail.com")

    def test_member_can_borrow_until_limit(self):
        """Active members may hold up to max_loans open loans."""
        self.assertTrue(self.member.can_borrow())
        self.member.add_loan("L0001")
        self.member.add_loan("L0002")
        self.member.add_loan("L0003")
        self.assertFalse(self.member.can_borrow())
        with self.assertRaises(LoanLimitError):
            self.member.add_loan("L0004")

    def test_member_remove_loan(self):
        """Removing a loan frees a borrowing slot; missing ID fails."""
        self.member.add_loan("L0001")
        self.member.remove_loan("L0001")
        self.assertEqual(self.member.active_loans, [])
        with self.assertRaises(ValueError):
            self.member.remove_loan("L0001")

    def test_member_deactivate_blocks_borrowing(self):
        """A deactivated member cannot borrow."""
        self.member.deactivate()
        self.assertFalse(self.member.active)
        self.assertFalse(self.member.can_borrow())
        with self.assertRaises(LoanLimitError):
            self.member.add_loan("L0001")

    def test_member_to_row_and_from_row_round_trip(self):
        """CSV conversion preserves details and does not store loans."""
        self.member.add_loan("L0001")
        self.member.deactivate()
        row = self.member.to_row()
        self.assertEqual(row["active"], "False")
        self.assertNotIn("active_loans", row)
        copy = Member.from_row(row)
        self.assertEqual(copy.member_id, "M001")
        self.assertEqual(copy.name, "Alice Smith")
        self.assertFalse(copy.active)
        self.assertEqual(copy.active_loans, [])

    def test_member_from_row_rejects_bad_active_value(self):
        """An active column other than True/False is a corrupt row."""
        row = {
            "member_id": "M001",
            "name": "Alice Smith",
            "email": "alice@mail.com",
            "active": "maybe",
        }
        with self.assertRaises(ValueError):
            Member.from_row(row)

    def test_member_str(self):
        """Member text shows ID, name, email and loan usage."""
        self.member.add_loan("L0001")
        self.member.add_loan("L0002")
        self.assertEqual(
            str(self.member),
            "M001 | Alice Smith (alice@mail.com) \u2013 2/3 loans",
        )


class LoanTests(unittest.TestCase):
    """Tests for the Loan class."""

    def setUp(self):
        """Create an open loan with fixed dates."""
        self.borrow = date(2026, 12, 1)
        self.due = date(2026, 12, 15)
        self.loan = Loan(
            "L0001", "9780141439518", "M001", self.borrow
        )

    def test_loan_due_date_is_fourteen_days_after_borrow(self):
        """A loan defaults to a 14-day loan period."""
        self.assertEqual(self.loan.due_date, self.borrow + timedelta(days=14))
        self.assertIsNone(self.loan.return_date)
        self.assertFalse(self.loan.is_returned())

    def test_not_overdue_on_due_date(self):
        """A loan due today is not overdue (plan test 10)."""
        self.assertFalse(self.loan.is_overdue(self.due))
        self.assertEqual(self.loan.days_overdue(self.due), 0)
        self.assertEqual(self.loan.calculate_fine(self.due), 0.0)
        self.assertTrue(
            self.loan.is_overdue(self.due + timedelta(days=1))
        )

    def test_fine_after_four_days_overdue(self):
        """Four overdue days at 0.50 per day gives 2.00 (plan test 8)."""
        today = self.due + timedelta(days=4)
        self.assertEqual(self.loan.days_overdue(today), 4)
        self.assertAlmostEqual(self.loan.calculate_fine(today), 2.00)

    def test_fine_is_capped_at_ten_euros(self):
        """Forty overdue days are capped at 10.00 (plan test 9)."""
        today = self.due + timedelta(days=40)
        self.assertEqual(self.loan.days_overdue(today), 40)
        self.assertAlmostEqual(self.loan.calculate_fine(today), 10.00)

    def test_returned_loan_counts_overdue_to_return_date(self):
        """A late return stops the clock at return_date."""
        late_return = self.due + timedelta(days=3)
        self.loan.mark_returned(late_return)
        self.assertTrue(self.loan.is_returned())
        self.assertFalse(
            self.loan.is_overdue(self.due + timedelta(days=30))
        )
        self.assertEqual(
            self.loan.days_overdue(self.due + timedelta(days=30)), 3
        )
        self.assertAlmostEqual(
            self.loan.calculate_fine(self.due + timedelta(days=30)), 1.50
        )

    def test_mark_returned_twice_raises_value_error(self):
        """A loan can only be returned once."""
        self.loan.mark_returned(self.due)
        with self.assertRaises(ValueError):
            self.loan.mark_returned(self.due)

    def test_loan_to_row_and_from_row_round_trip(self):
        """CSV conversion preserves dates; empty return_date means open."""
        row = self.loan.to_row()
        self.assertEqual(row["borrow_date"], "2026-12-01")
        self.assertEqual(row["due_date"], "2026-12-15")
        self.assertEqual(row["return_date"], "")
        copy = Loan.from_row(row)
        self.assertEqual(copy.borrow_date, self.borrow)
        self.assertEqual(copy.due_date, self.due)
        self.assertIsNone(copy.return_date)
        self.loan.mark_returned(self.due)
        returned_row = self.loan.to_row()
        self.assertEqual(returned_row["return_date"], "2026-12-15")
        returned_copy = Loan.from_row(returned_row)
        self.assertEqual(returned_copy.return_date, self.due)

    def test_loan_str_overdue(self):
        """Overdue loan text shows due date, days and fine."""
        today = date.today()
        due = today - timedelta(days=3)
        loan = Loan(
            "L0003", "9780141439518", "M001", due - timedelta(days=14)
        )
        self.assertEqual(
            str(loan),
            "L0003 | M001 \u2192 9780141439518 | due "
            f"{due.isoformat()} | OVERDUE 3 days (\u20ac1.50)",
        )

    def test_loan_str_returned(self):
        """Returned loan text shows the return date, not overdue."""
        self.loan.mark_returned(self.due)
        self.assertEqual(
            str(self.loan),
            "L0001 | M001 \u2192 9780141439518 | due 2026-12-15 "
            "| returned 2026-12-15",
        )


class CsvStorageTests(unittest.TestCase):
    """Tests for the CsvStorage class."""

    def setUp(self):
        """Use an isolated temporary data directory."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.storage = CsvStorage(self.tmp.name)

    def test_missing_files_return_empty_lists_with_warning(self):
        """Missing CSV files warn and give empty data, not a crash."""
        with self.assertWarns(UserWarning):
            self.assertEqual(self.storage.load_books(), [])
        with self.assertWarns(UserWarning):
            self.assertEqual(self.storage.load_members(), [])
        with self.assertWarns(UserWarning):
            self.assertEqual(self.storage.load_loans(), [])

    def test_save_and_load_round_trip(self):
        """Saved objects load back with the same values; no tmp left."""
        book = Book(
            "9780141439518", "Pride and Prejudice", "Jane Austen",
            1813, "Classic", 3, 2,
        )
        member = Member("M001", "Alice Smith", "alice@example.com", False)
        loan = Loan(
            "L0001", "9780141439518", "M001", date(2026, 12, 1),
            date(2026, 12, 15), date(2026, 12, 10),
        )
        self.storage.save_books([book])
        self.storage.save_members([member])
        self.storage.save_loans([loan])
        books = self.storage.load_books()
        self.assertEqual(len(books), 1)
        self.assertEqual(books[0].title, "Pride and Prejudice")
        self.assertEqual(books[0].copies_available, 2)
        members = self.storage.load_members()
        self.assertEqual(members[0].email, "alice@example.com")
        self.assertFalse(members[0].active)
        loans = self.storage.load_loans()
        self.assertEqual(loans[0].due_date, date(2026, 12, 15))
        self.assertEqual(loans[0].return_date, date(2026, 12, 10))
        tmp_files = list(Path(self.tmp.name).glob("*.tmp"))
        self.assertEqual(tmp_files, [])

    def test_bad_row_is_skipped_with_warning(self):
        """A corrupt CSV row is skipped while good rows still load."""
        books_path = Path(self.tmp.name) / "books.csv"
        books_path.write_text(
            "isbn,title,author,year,genre,copies_total,copies_available\n"
            "111,Good One,Author,2000,Genre,2,2\n"
            "222,Bad Year,Author,not-a-year,Genre,1,1\n"
            "333,Good Two,Author,2001,Genre,1,0\n",
            encoding="utf-8",
        )
        with self.assertWarns(UserWarning):
            books = self.storage.load_books()
        self.assertEqual([book.isbn for book in books], ["111", "333"])


class LibraryTests(unittest.TestCase):
    """Tests for the Library class and its business rules."""

    def setUp(self):
        """Build an in-memory library with two books and one member."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.storage = CsvStorage(self.tmp.name)
        self.library = Library(self.storage)
        self.today = date(2026, 12, 17)
        self.book = Book(
            "111", "1984", "George Orwell", 1949, "Dystopian", 2
        )
        self.single = Book(
            "222", "Dune", "Frank Herbert", 1965, "Science Fiction", 1
        )
        self.library.add_book(self.book)
        self.library.add_book(self.single)
        self.member = self.library.register_member(
            "Alice Smith", "alice@example.com"
        )

    def test_borrow_available_book(self):
        """Borrowing creates a loan and updates copies and member."""
        loan = self.library.borrow_book(
            self.member.member_id, "111", self.today
        )
        self.assertEqual(loan.loan_id, "L0001")
        self.assertEqual(
            loan.due_date, self.today + timedelta(days=14)
        )
        self.assertEqual(self.book.copies_available, 1)
        self.assertEqual(self.member.active_loans, ["L0001"])
        self.assertIs(self.library.loans["L0001"], loan)

    def test_borrow_with_no_copies_left(self):
        """No available copy raises and leaves data unchanged."""
        other = self.library.register_member(
            "Ben Carter", "ben@example.com"
        )
        self.library.borrow_book(other.member_id, "222", self.today)
        with self.assertRaises(BookUnavailableError):
            self.library.borrow_book(
                self.member.member_id, "222", self.today
            )
        self.assertEqual(self.single.copies_available, 0)
        self.assertEqual(self.member.active_loans, [])
        self.assertEqual(len(self.library.loans), 1)

    def test_borrow_fourth_book_raises_loan_limit(self):
        """A member cannot hold more than three open loans."""
        self.library.add_book(
            Book("333", "Third", "A", 2000, "G", 1)
        )
        self.library.add_book(
            Book("444", "Fourth", "A", 2001, "G", 1)
        )
        for isbn in ("111", "222", "333"):
            self.library.borrow_book(
                self.member.member_id, isbn, self.today
            )
        with self.assertRaises(LoanLimitError):
            self.library.borrow_book(
                self.member.member_id, "444", self.today
            )
        self.assertEqual(len(self.library.loans), 3)
        self.assertEqual(self.library.books["444"].copies_available, 1)

    def test_inactive_member_cannot_borrow(self):
        """A deactivated member is refused before any change."""
        self.member.deactivate()
        with self.assertRaises(LoanLimitError):
            self.library.borrow_book(
                self.member.member_id, "111", self.today
            )
        self.assertEqual(self.book.copies_available, 2)
        self.assertEqual(self.library.loans, {})

    def test_borrow_with_unknown_isbn_or_member(self):
        """Unknown ISBN or member raises the matching error."""
        with self.assertRaises(BookNotFoundError):
            self.library.borrow_book(
                self.member.member_id, "999", self.today
            )
        with self.assertRaises(MemberNotFoundError):
            self.library.borrow_book("M999", "111", self.today)

    def test_return_book(self):
        """Returning sets return_date, restores copy and frees loan."""
        loan = self.library.borrow_book(
            self.member.member_id, "111", self.today
        )
        return_day = self.today + timedelta(days=2)
        fine = self.library.return_book(loan.loan_id, return_day)
        self.assertEqual(fine, 0.0)
        self.assertEqual(loan.return_date, return_day)
        self.assertTrue(loan.is_returned())
        self.assertEqual(self.book.copies_available, 2)
        self.assertEqual(self.member.active_loans, [])

    def test_return_same_loan_twice(self):
        """Returning twice raises LibraryError and does not add a copy."""
        loan = self.library.borrow_book(
            self.member.member_id, "111", self.today
        )
        self.library.return_book(loan.loan_id, self.today)
        with self.assertRaises(LibraryError):
            self.library.return_book(loan.loan_id, self.today)
        self.assertEqual(self.book.copies_available, 2)

    def test_return_late_book_charges_fine(self):
        """A book returned four days late returns a 2.00 fine."""
        loan = self.library.borrow_book(
            self.member.member_id, "111", date(2026, 12, 1)
        )
        fine = self.library.return_book(
            loan.loan_id, date(2026, 12, 19)
        )
        self.assertAlmostEqual(fine, 2.00)

    def test_return_unknown_loan_raises_library_error(self):
        """Returning a missing loan ID is a LibraryError, not KeyError."""
        with self.assertRaises(LibraryError):
            self.library.return_book("L9999", self.today)

    def test_save_then_load_round_trip(self):
        """Saved library data loads into a new Library unchanged."""
        loan = self.library.borrow_book(
            self.member.member_id, "111", self.today
        )
        self.library.save()
        loaded = Library(CsvStorage(self.tmp.name))
        loaded.load()
        self.assertEqual(set(loaded.books), {"111", "222"})
        self.assertEqual(loaded.books["111"].copies_available, 1)
        self.assertEqual(set(loaded.members), {"M001"})
        self.assertEqual(loaded.members["M001"].email, "alice@example.com")
        self.assertEqual(loaded.members["M001"].active_loans, ["L0001"])
        loaded_loan = loaded.loans[loan.loan_id]
        self.assertEqual(loaded_loan.due_date, loan.due_date)
        self.assertIsNone(loaded_loan.return_date)

    def test_load_csv_with_bad_row_skips_it(self):
        """One corrupt books.csv row does not stop other rows loading."""
        self.storage.save_books([self.book])
        books_path = Path(self.tmp.name) / "books.csv"
        with books_path.open("a", encoding="utf-8") as handle:
            handle.write("bad,Bad,Author,not-a-year,Genre,1,1\n")
        loaded = Library(CsvStorage(self.tmp.name))
        with self.assertWarns(UserWarning):
            loaded.load()
        self.assertEqual(list(loaded.books), ["111"])
        self.assertEqual(loaded.books["111"].title, "1984")

    def test_add_duplicate_isbn_raises_value_error(self):
        """Adding a book with an existing ISBN raises ValueError."""
        duplicate = Book(
            "111", "Copy", "Someone", 2000, "Genre", 1
        )
        with self.assertRaises(ValueError):
            self.library.add_book(duplicate)

    def test_remove_book_on_loan_raises(self):
        """A book with a copy on loan cannot be removed."""
        loan = self.library.borrow_book(
            self.member.member_id, "111", self.today
        )
        with self.assertRaises(BookUnavailableError):
            self.library.remove_book("111")
        self.assertIn("111", self.library.books)
        self.library.return_book(loan.loan_id, self.today)
        self.library.remove_book("111")
        self.assertNotIn("111", self.library.books)

    def test_search_lowercase_orwell_finds_1984(self):
        """Case-insensitive search finds a book by its author."""
        results = self.library.search_books("orwell")
        self.assertEqual([book.isbn for book in results], ["111"])

    def test_register_member_generates_sequential_ids(self):
        """Member IDs are M001, M002, ... and validation still applies."""
        second = self.library.register_member(
            "Ben Carter", "ben@example.com"
        )
        self.assertEqual(second.member_id, "M002")
        with self.assertRaises(ValueError):
            self.library.register_member("No Email", "bad-email")

    def test_find_book_and_member_not_found(self):
        """Unknown IDs raise the specific not-found errors."""
        with self.assertRaises(BookNotFoundError):
            self.library.find_book("999")
        with self.assertRaises(MemberNotFoundError):
            self.library.find_member("M999")

    def test_member_loans_and_list_overdue(self):
        """Open loans are listed and overdue ones include their fine."""
        loan = self.library.borrow_book(
            self.member.member_id, "111", date(2026, 12, 1)
        )
        self.assertEqual(
            self.library.member_loans(self.member.member_id), [loan]
        )
        overdue = self.library.list_overdue(date(2026, 12, 17))
        self.assertEqual(len(overdue), 1)
        overdue_loan, fine = overdue[0]
        self.assertIs(overdue_loan, loan)
        self.assertAlmostEqual(fine, 1.00)
        with self.assertRaises(MemberNotFoundError):
            self.library.member_loans("M999")

    def test_load_rebuilds_active_loans_from_open_loans(self):
        """Member.active_loans comes from open loans in loans.csv."""
        loan = self.library.borrow_book(
            self.member.member_id, "111", self.today
        )
        self.library.save()
        loaded = Library(CsvStorage(self.tmp.name))
        loaded.load()
        self.assertEqual(
            loaded.members[self.member.member_id].active_loans,
            [loan.loan_id],
        )


class MainTests(unittest.TestCase):
    """Tests for menu helpers in main.py."""

    def test_ask_int_reprompts_until_valid(self):
        """Letters trigger a message and the question is asked again."""
        with (
            patch("builtins.input", side_effect=["abc", "12"]) as mocked,
            patch("builtins.print") as mocked_print,
        ):
            self.assertEqual(ask_int("Year: "), 12)
        self.assertEqual(mocked.call_count, 2)
        mocked_print.assert_called_once_with("Please enter a number.")


if __name__ == "__main__":
    unittest.main()
