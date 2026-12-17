# Build log — Library Management System

Plan followed: `../Library Project Plan.md`
Working rules: `executing-plans` + `test-driven-development` skills, TDD
(red -> green) for every module, and this file is the progress ledger.

## Setup

- **Step 1 — Located a Python interpreter.** `python` is not on PATH on
  this machine. Checked `where py`, `where python3` and common install
  folders: the Windows `py` launcher works and reports Python 3.14.0
  (`C:\Users\shaur\AppData\Local\Python\pythoncore-3.14-64\python.exe`).
  *Why:* the plan needs Python 3.10+; all later commands use `py`.
- **Step 2 — Installed flake8.** `py -m pip install flake8` (7.5.0).
  *Why:* plan section 9 requires `flake8 .` to report zero warnings.
- **Step 3 — Created project repo.** New folder `library-system/`
  (keeps the assessment briefs out of the deliverable repo) and
  `git init -b library-system`. *Why:* plan asks for a repository with
  small commits; the skill says never work on `main`/`master`, so the
  branch is `library-system`. Ruling: work lives in the working folder
  `library-system/` rather than the parent folder that holds unrelated
  assessment briefs — cost if wrong: the user moves files up one level.
- **Step 4 — Added `.gitignore` and placeholder `README.md`.** *Why:*
  plan Day 1 says create folders and an empty README; ignoring
  `__pycache__`/`*.tmp` keeps commits clean.
- **Step 5 — Ruling: `log.md` replaces the skill's `.superpowers` ledger.**
  The user explicitly asked for `log.md` logging every step, error and
  fix; the plan is prose (not superpowers Task briefs), so its sections
  are executed as milestones and recorded here. *Cost if wrong:* none,
  the requested log exists and is complete.

### Errors so far and fixes

- **Error:** `python --version` and `pip` not recognized (Windows Store
  alias). **Fix:** use `py` launcher / `py -m pip`; verified with
  `py --version` (3.14.0) and `py -m flake8 --version` (7.5.0).
- **Error:** initial `git status` failed with "not a git repository".
  **Fix:** ran `git init -b library-system` inside `library-system/`.

## Milestone 1 — Exceptions and Book class

- **Step 6 — Wrote Book tests first in `tests/test_library.py`.** Covered
  validation (copies, year, availability bounds), default availability,
  check-out at zero copies, return above total, case-insensitive matches,
  CSV row round trip, `__str__`, and the `LibraryError` hierarchy.
  *Why:* TDD red step and plan section 4.1/8.
- **Step 7 — Ran `py -m unittest discover tests`.** RED: `ModuleNotFound`
  for `library` (expected, code not written yet). *Why:* confirm tests
  fail before implementation.
- **Step 8 — Implemented `library/exceptions.py` (5 exception classes)
  and `library/book.py` (`Book`).** Used `to_row()` returning CSV-ready
  strings and `from_row()` converting numbers back; added optional
  `copies_available` defaulting to `copies_total` (a newly added book is
  fully available). *Why:* plan sections 4.1, 4.6, 5 and 9.
- **Step 9 — Re-ran tests and flake8.** `Ran 8 tests ... OK`; flake8 no
  output (zero warnings). Commit: `Add Book class, exceptions and tests`.
  *Why:* task completion contract and plan section 9.

## Milestone 2 — Member class

- **Step 10 — Wrote Member tests first** (validation of blank name and
  email without `@`, 3-loan limit, remove/unknown loan, deactivation,
  CSV round trip, bad `active` value, `__str__`). *Why:* TDD red and plan
  section 4.2.
- **Step 11 — Ran tests:** RED with `ModuleNotFoundError: library.member`.
  **Step 12 — Implemented `library/member.py`.** `max_loans = 3` class
  constant; `active_loans` kept in memory only and excluded from CSV;
  `add_loan` raises `LoanLimitError` for both inactive members and the
  limit. *Why:* plan sections 3, 4.2.
- **Step 13 — Re-ran tests and flake8:** 15 tests OK, flake8 clean.
  Commit: `Add Member class and tests`. *Why:* completion contract.

### Errors so far and fixes

- **Error:** Member test run RED with `ModuleNotFoundError: library.member`
  (expected before implementation). **Fix:** created `library/member.py`;
  rerun passed 15/15.

## Milestone 3 — Loan class

- **Step 14 — Wrote Loan tests first** covering plan tests 8, 9 and 10
  (fine after 4 days = 2.00, 40 days capped at 10.00, not overdue on the
  due date), 14-day default due date, returned-loan overdue counting to
  `return_date`, double return `ValueError`, CSV round trip and `__str__`.
  *Why:* TDD red and plan sections 4.3, 8.
- **Step 15 — Ran tests:** RED with `ModuleNotFoundError: library.loan`.
  **Step 16 — Implemented `library/loan.py`** with `LOAN_DAYS = 14`,
  `FINE_PER_DAY = 0.50`, `MAX_FINE = 10.00`; every date method takes an
  optional `today` for deterministic tests (plan section 4.3). Rounded
  fine to 2 decimals to avoid float noise. *Why:* plan sections 3, 4.3.
- **Step 17 — Re-ran tests and flake8:** 24 tests OK, flake8 clean.
  Commit: `Add Loan class and fine tests`. *Why:* completion contract.

## Milestone 4 — CsvStorage and sample data

- **Step 18 — Wrote CsvStorage tests first:** missing files warn and return
  empty lists, save/load round trip of all three object types with no
  leftover `.tmp` files, bad CSV row skipped with warning while good rows
  load. *Why:* TDD red and plan sections 4.5, 7.
- **Step 19 — Ran tests:** RED (`ModuleNotFoundError: library.storage`).
  **Step 20 — Implemented `library/storage.py`.** `csv.DictReader` /
  `DictWriter`, `_read` warns via `warnings.warn` and skips rows raising
  `KeyError/ValueError/TypeError/csv.Error`, `_write` writes
  `<name>.csv.tmp` then `os.replace` and cleans the tmp file on `OSError`.
  *Why:* plan section 4.5 and exception map.
- **Step 21 — Created sample CSVs in `data/`:** 15 books over 7 genres,
  6 members (M004 inactive), 11 loans (4 open, 7 returned; L0001 and
  L0003 open and overdue on 2026-12-17; next generated ID is L0012 to
  match the plan's example session). Verified consistency with a quick
  `py -` script: book `copies_available` equals total minus open loans,
  overdue list is L0001 (2 days, €1.00) and L0003 (5 days, €2.50).
  *Why:* plan sections 5 and 6.
- **Step 22 — Re-ran tests and flake8:** 27 tests OK, flake8 clean.
  Commit: `Add CSV storage, sample data and tests`. *Why:* completion
  contract.

## Milestone 5 — Library class

- **Step 23 — Wrote Library tests first** covering plan tests 1–7 and
  11–14: borrow updates loan/copies/member, no copies left, 4th loan
  limit, inactive member, unknown ISBN/member, return with fine 0,
  double return, late return fine, unknown loan, save/load round trip,
  bad CSV row, duplicate ISBN, remove book on loan, lowercase search,
  sequential member IDs, member loans/overdue list, and rebuilding
  `active_loans` on load. *Why:* TDD red and plan sections 4.4, 8.
- **Step 24 — Ran tests:** RED (`ModuleNotFoundError: library.library`).
  **Step 25 — Implemented `library/library.py`.** All borrow rules are
  checked before any mutation; `borrow_book` sets `due_date` using
  `LOAN_DAYS`; `return_book` converts missing/already-returned loans to
  `LibraryError` and returns the fine; `load()` rebuilds each member's
  `active_loans` from open loans; `_next_loan_id` generates `L####`.
  *Why:* plan sections 3, 4.4, 7.
- **Step 26 — Re-ran tests and flake8:** 45 tests OK, flake8 clean.
  Commit: `Add Library business logic and tests`. *Why:* completion
  contract.

## Milestone 6 — Menu (`main.py`)

- **Step 27 — Wrote a failing test for `ask_int`** (letters then valid
  number: prints "Please enter a number." and asks again). RED
  (`ModuleNotFoundError: main`). *Why:* TDD for the non-trivial input
  loop.
- **Step 28 — Implemented `main.py`:** numbered menu, `ask_int`,
  handler functions mapped in a `dict`, `LibraryError`/`ValueError`
  caught once per loop iteration, `KeyboardInterrupt`/`EOFError` save in
  `finally` then "Goodbye.". Ruling: the loop catches `(LibraryError,
  ValueError)` — the plan says `LibraryError` only, but `add_book` and
  `register_member` raise `ValueError` for duplicate ISBN / bad member
  data and the menu must not crash. *Cost if wrong:* none, broader catch
  only affects user-facing input errors. Ruling: `main()` resolves the
  data folder relative to `main.py` so it works from any working
  directory. *Cost if wrong:* none for `python main.py` from repo root.
- **Step 29 — Tests and flake8:** 46 tests OK, flake8 clean. Commit:
  `Add command-line menu with input validation`.
- **Step 30 — Manual test of every menu option** with good and bad input
  (list, search hit/miss, add valid/duplicate/bad year/copies=0, remove
  added/on-loan/unknown, register valid/bad email/blank name, list,
  borrow valid/unknown ISBN/inactive/limit/unavailable, return on-time/
  overdue/double/unknown, member loans hit/miss, overdue list, invalid
  menu option, exit) via piped input against the sample data. Then
  verified EOF exit and a simulated Ctrl+C both save and print
  "Goodbye." (exit 0). Sample data restored with `git checkout -- data`
  afterwards. *Why:* plan section 8 requires by-hand coverage and
  screenshots can be taken from this session.

### Errors found during manual testing and fixes

- **Error (fixed):** the first piped run failed on `9` (member loans)
  and `10` (overdue list) with `Error: 'charmap' codec can't encode
  character '\u2192'` — redirected Windows stdout defaults to cp1252,
  which cannot encode `→`, `€` or `–`; the `ValueError` subclass
  `UnicodeEncodeError` was even caught by the menu error handler and
  masked as an "Error:". **Fix:** added
  `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` at the
  start of `main()` (guarded by `hasattr`). Re-ran the full manual
  session with UTF-8 console output: all options printed correctly
  (`L0013 | M001 → 9780441013593 ...`, `L0003 | M002 → Dune | 5 days
  overdue | fine €2.50`). *Why:* keeps the plan's Unicode output format
  without crashing redirected Windows runs.
- **Error (test script, not app):** the manual input script expected the
  next loan ID to be `L0015`, but M001's failed borrows do not consume
  IDs, so M002's Single Copy loan was `L0014` and returning `L0015`
  correctly gave "Loan not found: L0015". **Fix:** corrected the test
  input to return `L0014`; no app change. Ruling: loan/member IDs are
  only allocated on success (IDs stay sequential without gaps).
  *Cost if wrong:* none, matches plan's generate-next-ID rule.
- **Error (test script, not app):** the Ctrl+C simulation called the
  imported module `main()` instead of `main.main()`, giving `TypeError:
  'module' object is not callable`. **Fix:** called `main.main()`; the
  simulated Ctrl+C then printed "Goodbye." with exit code 0 and saved
  data.

## Milestone 7 — README and final checks

- **Step 31 — Wrote the full `README.md`** following plan section 10
  (title/purpose, requirements, installation, running, tests, example
  session, features, project structure, CSV formats, author). Ruling:
  author set to Shaurya Rathaur from the local git config; the clone URL
  is left as `<your-repository-url>` until a GitHub remote exists.
  *Cost if wrong:* the user edits two lines before submission.
- **Step 32 — Ran final verification:** `py -m unittest discover tests`
  (46 tests OK) and `py -m flake8 .` (zero warnings). *Why:* plan
  sections 8, 9 and 13.
- **Step 33 — Ruling: final self-review** (no fresh reviewer subagent
  used; single-session build per user request). Checked plan section 13
  checklist items that apply to code: 5 classes with 4+ methods,
  loops/conditionals, CSV I/O, custom exceptions raised/caught, modules,
  flake8 clean, docstrings, all tests pass, README sections, sample data
  committed. *Cost if wrong:* a second pair of eyes might spot style
  nits, none known.

### Errors so far and fixes

- **Error:** Library test run RED with `ModuleNotFoundError:
  library.library`. **Fix:** created `library/library.py`; rerun passed
  45/45.
- **Error:** `main.py` test RED with `ModuleNotFoundError: main`.
  **Fix:** created `main.py`; rerun passed 46/46.

## Milestone 8 — README and .gitignore polish

- **Step 34 — Rewrote `README.md` and expanded `.gitignore`.** README now
  includes accurate features (inactive-member status enforced rather than
  claiming a menu deactivate option), menu listing, business rules table,
  testing summary, design overview, sample data notes, and example session.
  `.gitignore` now covers Python caches, virtual envs, build/test output,
  IDE folders, temp files and OS files while keeping `data/*.csv` tracked.
  *Why:* user asked for a suitable README and `.gitignore`; plan section 10.
  *Cost if wrong:* none, content matches the code.

## Milestone 9 — GitHub repository

- **Step 35 — Connected the GitHub repo and pushed.** Repository
  `https://github.com/malikshaurya/Library-Management-System-.git`; renamed
  local branch `library-system` to `main` to match GitHub's default; README
  clone URL updated to the real repo. *Why:* user asked to push.
  *Cost if wrong:* author line may need checking by the user.

## Remaining before submission (not code)

- Check the README author line against the name on the report.
- Take screenshots (unit test output, manual session, flake8) and draw
  the class diagram for the report.
- Write the PDF report (sections 12 of the plan) under 3,000 words with
  the repository link and Harvard references.
- **Error (PowerShell noise):** `py -m unittest` writes progress to stderr,
  which PowerShell shows as a NativeCommandError banner even when tests
  pass. **Fix:** read the final summary lines (`OK`) and exit code; no code
  change needed. *Why:* output format quirk of PowerShell, not a failure.
