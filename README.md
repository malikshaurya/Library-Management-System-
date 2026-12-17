# Library Management System

A terminal-based library management program for a small community library,
written in Python using only the standard library. Staff can manage a book
catalogue, register members, borrow and return books with the library rules
enforced, and see overdue loans and the fines owed. All data is stored in
CSV files so it persists after the program closes.

## Features

- Add, remove, list and search books (case-insensitive search across title,
  author and genre)
- Register and list members with automatic sequential IDs (`M001`, `M002`, ...)
  and active/inactive status (inactive members cannot borrow)
- Borrow and return books with all business rules checked before any data
  changes, so a failed operation leaves the data untouched
- Overdue loan list showing days overdue and the fine owed
- CSV persistence using `csv.DictReader` / `csv.DictWriter`, with writes
  through a temporary file and `os.replace` so a crash cannot corrupt data
- Missing CSV files start with empty data and a warning; a corrupt CSV row is
  skipped with a warning while the other rows still load
- Input validation and a custom `LibraryError` exception hierarchy so bad
  input never crashes the menu; Ctrl+C saves before exiting

## Requirements

- Python 3.10 or newer
- No external packages (standard library only)
- Optional for development: `flake8` for style checks

## Installation

Replace `<your-username>` with your GitHub username after pushing:

```bash
git clone https://github.com/<your-username>/library-system.git
cd library-system
```

## Usage

```bash
python main.py
```

On Windows, if `python` is not on PATH, run `py main.py`.

The program shows a numbered menu:

```text
===== City Library =====
1. List all books
2. Search books
3. Add a book
4. Remove a book
5. Register member
6. List members
7. Borrow a book
8. Return a book
9. Show a member's loans
10. Show overdue loans and fines
0. Save and exit
Choose an option:
```

### Example session

Using the included sample data (dated 2026-12-17):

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
L0001 | M001 → Pride and Prejudice | 2 days overdue | fine €1.00
L0003 | M002 → Dune | 5 days overdue | fine €2.50
```

## Business rules

| Rule | Value |
|---|---|
| Loan period | 14 days |
| Maximum open loans per member | 3 |
| Fine per overdue day | €0.50 |
| Maximum fine per loan | €10.00 |
| Inactive members borrowing | Not allowed |
| Remove a book with copies on loan | Not allowed |
| Duplicate ISBN | Not allowed |
| Member ID format | `M001`, `M002`, ... |
| Loan ID format | `L0001`, `L0002`, ... |
| Date format in CSVs | ISO `YYYY-MM-DD` |

## Testing

```bash
python -m unittest discover tests
```

The `unittest` suite (`tests/test_library.py`) contains 46 tests covering
all classes, the 15 scenarios from the project plan (borrowing rules, due
date boundary, fine cap, CSV round trip, corrupt rows, etc.), and the
`ask_int` menu helper. Tests use temporary folders and fixed dates, so the
real data files and system clock are never touched.

Style check (development only):

```bash
flake8 .
```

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
└── .gitignore               # Ignores Python caches, temp files, IDEs
```

## Data files

### `data/books.csv`

```text
isbn,title,author,year,genre,copies_total,copies_available
9780141439518,Pride and Prejudice,Jane Austen,1813,Classic,3,2
```

### `data/members.csv`

```text
member_id,name,email,active
M001,Alice Smith,alice@example.com,True
```

### `data/loans.csv`

```text
loan_id,isbn,member_id,borrow_date,due_date,return_date
L0001,9780141439518,M001,2026-12-01,2026-12-15,
```

An empty `return_date` means the book is still on loan. The sample dataset
contains 15 books across 7 genres, 6 members (M004 is inactive) and 11 loans
(4 open, 7 returned; L0001 and L0003 are overdue on 2026-12-17). All sample
data is made up for this project and uses `example.com` email addresses.

## Design overview

- **`Book`, `Member`, `Loan`** — data models with validation and CSV row
  conversion (`to_row()` / `from_row()`).
- **`Library`** — enforces business rules; keeps `books`, `members` and
  `loans` dictionaries; rebuilds each member's `active_loans` from open loans
  when loading.
- **`CsvStorage`** — reads/writes the three CSV files; separate from business
  logic so the storage format could change later.
- **`exceptions.py`** — `LibraryError` base with `BookNotFoundError`,
  `BookUnavailableError`, `MemberNotFoundError` and `LoanLimitError`.
- **`main.py`** — only module that talks to the user; catches errors once per
  menu iteration.

## Author

Shaurya Rathaur
