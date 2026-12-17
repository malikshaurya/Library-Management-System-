"""Unit tests for the library management system."""
import unittest
from datetime import date

from library.book import Book
from library.exceptions import BookUnavailableError, LibraryError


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


if __name__ == "__main__":
    unittest.main()
