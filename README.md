# Library Management System

A terminal-based library management program for a small community library.
Staff can manage a book catalogue, register members, borrow and return
books with the library rules enforced, and see overdue loans and the fines
owed. All data is stored in CSV files so it persists after the program
closes.

## Requirements

- Python 3.10 or newer
- No external packages (standard library only)

## Installation

```bash
git clone <your-repository-url>
cd library-system
```

## Running

```bash
python main.py
```

On Windows machines where `python` is not on PATH, use `py main.py`.

## Running tests

```bash
python -m unittest discover tests
```

## Example usage

```text
Choose an option: 7
Member ID: M001
ISBN: 9780451524935
Borrowed "1984". Loan L0012, due 2026-12-31.

Choose an option: 7
Member ID: M001
ISBN: 0000000000
Error: No book with ISBN 0000000000.

Choose an option: 10
L0003 | M002 → Dune | 5 days overdue | fine €2.50
```

## Features

- Add, remove, list and search books by title, author or genre
- Register, list and deactivate members with sequential IDs (`M001`, ...)
- Borrow and return books with rules enforced:
  - 14-day loan period
  - maximum 3 open loans per member
  - inactive members cannot borrow
  - a book cannot be removed while copies are on loan
  - unique ISBN per book
- Overdue loans list with days overdue and fines (€0.50 per day, capped
  at €10.00 per loan)
- CSV persistence with safe temporary-file writes, skipping corrupt rows
  with a warning instead of crashing
- Input validation and custom exceptions so bad input never crashes the
  menu; Ctrl+C saves before exiting

## Project structure

```text
library-system/
├── main.py                  # Numbered terminal menu and input handlers
├── library/
│   ├── __init__.py          # Package marker
│   ├── book.py              # Book catalogue model
│   ├── member.py            # Member model and loan-limit rule
│   ├── loan.py              # Loan model, due dates and fines
│   ├── library.py           # Business rules coordinating all objects
│   ├── storage.py           # CSV reading and atomic writing
│   └── exceptions.py        # Custom LibraryError hierarchy
├── data/
│   ├── books.csv            # 15 sample books across 7 genres
│   ├── members.csv          # 6 sample members, one inactive
│   └── loans.csv            # Open, returned and overdue sample loans
├── tests/
│   └── test_library.py      # unittest suite
├── log.md                   # Development log (steps, errors and fixes)
├── README.md                # This file
└── .gitignore
```

## Data files

### `data/books.csv`

```text
isbn,title,author,year,genre,copies_total,copies_available
```

### `data/members.csv`

```text
member_id,name,email,active
```

### `data/loans.csv`

```text
loan_id,isbn,member_id,borrow_date,due_date,return_date
```

Dates use ISO format `YYYY-MM-DD`; an empty `return_date` means the book
is still on loan. All sample data is made up for this project (emails use
`example.com`).

## Author

Shaurya Rathaur
