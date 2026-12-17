"""Command-line menu for the City Library management system."""
import sys
from collections.abc import Callable
from pathlib import Path

from library.book import Book
from library.exceptions import LibraryError
from library.library import Library
from library.storage import CsvStorage


def show_menu() -> None:
    """Print the numbered main menu."""
    print("===== City Library =====")
    print("1. List all books")
    print("2. Search books")
    print("3. Add a book")
    print("4. Remove a book")
    print("5. Register member")
    print("6. List members")
    print("7. Borrow a book")
    print("8. Return a book")
    print("9. Show a member's loans")
    print("10. Show overdue loans and fines")
    print("0. Save and exit")


def ask_int(prompt: str) -> int:
    """Keep asking until the user enters a valid integer.

    Args:
        prompt: Text shown before each input attempt.

    Returns:
        The integer entered by the user.
    """
    while True:
        try:
            return int(input(prompt).strip())
        except ValueError:
            print("Please enter a number.")


def list_books(library: Library) -> None:
    """Print every book in the catalogue."""
    if not library.books:
        print("No books in the catalogue.")
        return
    for book in library.books.values():
        print(book)


def search_books(library: Library) -> None:
    """Ask for search text and print matching books."""
    query = input("Search (title, author or genre): ")
    results = library.search_books(query)
    if not results:
        print("No matching books.")
        return
    for book in results:
        print(book)


def add_book(library: Library) -> None:
    """Ask for new book details and add the book."""
    isbn = input("ISBN: ").strip()
    title = input("Title: ").strip()
    author = input("Author: ").strip()
    year = ask_int("Year: ")
    genre = input("Genre: ").strip()
    copies = ask_int("Number of copies: ")
    book = Book(isbn, title, author, year, genre, copies)
    library.add_book(book)
    print(f'Added "{book.title}".')


def remove_book(library: Library) -> None:
    """Ask for an ISBN and remove that book."""
    isbn = input("ISBN: ").strip()
    library.remove_book(isbn)
    print(f"Removed book {isbn}.")


def register_member(library: Library) -> None:
    """Ask for member details and register a new member."""
    name = input("Name: ").strip()
    email = input("Email: ").strip()
    member = library.register_member(name, email)
    print(f"Registered {member.member_id}: {member.name}.")


def list_members(library: Library) -> None:
    """Print every registered member."""
    if not library.members:
        print("No members registered.")
        return
    for member in library.members.values():
        print(member)


def borrow_book(library: Library) -> None:
    """Ask for member ID and ISBN, then borrow the book."""
    member_id = input("Member ID: ").strip()
    isbn = input("ISBN: ").strip()
    loan = library.borrow_book(member_id, isbn)
    book = library.find_book(isbn)
    print(
        f'Borrowed "{book.title}". Loan {loan.loan_id}, '
        f"due {loan.due_date.isoformat()}."
    )


def return_book(library: Library) -> None:
    """Ask for a loan ID, return it and report any fine."""
    loan_id = input("Loan ID: ").strip()
    fine = library.return_book(loan_id)
    if fine > 0:
        print(f"Returned {loan_id}. Fine due: \u20ac{fine:.2f}.")
    else:
        print(f"Returned {loan_id}. No fine.")


def member_loans(library: Library) -> None:
    """Ask for a member ID and print their open loans."""
    member_id = input("Member ID: ").strip()
    loans = library.member_loans(member_id)
    if not loans:
        print(f"{member_id} has no open loans.")
        return
    for loan in loans:
        print(loan)


def list_overdue(library: Library) -> None:
    """Print overdue loans with days overdue and fines."""
    overdue = library.list_overdue()
    if not overdue:
        print("No overdue loans.")
        return
    for loan, fine in overdue:
        book = library.find_book(loan.isbn)
        days = loan.days_overdue()
        unit = "day" if days == 1 else "days"
        print(
            f"{loan.loan_id} | {loan.member_id} \u2192 "
            f"{book.title} | {days} {unit} overdue | "
            f"fine \u20ac{fine:.2f}"
        )


def main() -> None:
    """Load data and run the menu loop until the user exits."""
    # Redirected Windows stdout defaults to cp1252 and cannot print →/€/–.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    storage = CsvStorage(Path(__file__).resolve().parent / "data")
    library = Library(storage)
    library.load()
    handlers: dict[str, Callable[[Library], None]] = {
        "1": list_books,
        "2": search_books,
        "3": add_book,
        "4": remove_book,
        "5": register_member,
        "6": list_members,
        "7": borrow_book,
        "8": return_book,
        "9": member_loans,
        "10": list_overdue,
    }
    try:
        while True:
            show_menu()
            choice = input("Choose an option: ").strip()
            if choice == "0":
                break
            handler = handlers.get(choice)
            if handler is None:
                print("Invalid option.")
                continue
            try:
                handler(library)
            except (LibraryError, ValueError) as exc:
                print(f"Error: {exc}")
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        library.save()
    print("Goodbye.")


if __name__ == "__main__":
    main()
