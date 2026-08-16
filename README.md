# Campus Canteen Checkout System

**Done by: Billa Shashank**

## 1. Project overview

A small, realistically-validated web app for placing a canteen order:
pick items, enter quantities, check out, get an order ID, a subtotal, a
student discount (if you qualify), and a final total — all priced and
enforced on the server, never trusted from the browser.

## 2. Problem statement

A campus canteen checkout has to get a handful of unglamorous things
right every single time: never sell more of an item than exists, never
let the browser dictate the price, never let one bad item in a cart
silently corrupt stock for the other items in the same order, and give
useful error messages when something's wrong instead of a raw crash.
This project implements exactly one flow — placing an order — but
implements it completely, including all of that.

## 3. Key functionality

* Browse the live menu (name, price, stock).
* Enter a name, pick items and quantities, submit an order.
* See order ID, itemized subtotal, student discount, and final total.
* Clear success/error messages for every failure case.

## 4. Business rules

All enforced server-side in `app.py`:

1. Customer name is required.
2. Customer name capped at 60 characters.
3. At least one item must be selected.
4. Quantity must be a true integer.
5. Quantity must be between 1 and 10.
6. Duplicate menu items in one order are rejected.
7. The menu item must exist.
8. The menu item must be active.
9. Requested quantity cannot exceed current stock.
10. Prices always come from the database, never the client.
11. The client's price/discount/total fields are ignored entirely.
12. Minimum order value is ₹50.
13. Stock is only reduced after the whole order validates successfully.
14. Order creation and stock reduction happen in one transaction.
15. Invalid requests return clear, specific error messages.
16. Internal/database errors are never shown to the user.
17. *(Added in Stage 3)* Orders with a pre-discount subtotal ≥ ₹200 get an
    automatic 10% student discount, calculated server-side.

## 5. Technology stack

* Backend: Python 3, Flask
* Database: SQLite (stdlib `sqlite3`, parameterized queries only)
* Frontend: HTML, CSS, vanilla JavaScript
* Testing: pytest-style tests (see section 14 for how they were actually
  run in this build environment) + Playwright for real browser tests

## 6. Architecture summary

Browser → Flask routes (`app.py`) → `process_checkout()` (validation,
pricing, discount) → one SQLite transaction (`models.py`) → JSON response
→ browser renders whatever the server computed. Full detail in
`docs/ARCHITECTURE.md`.

## 7. Project structure

```
campus-canteen/
  app.py                  Flask routes + checkout business logic
  models.py                SQLite connection, schema, seed data
  requirements.txt
  run_tests.py              Offline test runner (see section 14)
  templates/
    index.html
  static/
    style.css
    script.js
  tests/
    conftest.py             Shared fixtures (client, menu_ids, live_server)
    test_checkout.py         Business rules: happy path/edge/invalid/security
    test_discount.py         Student discount feature tests
    test_e2e.py              Playwright browser tests
  shim/
    pytest.py                Minimal offline pytest-compatible shim (see section 14)
  docs/
    ARCHITECTURE.md
    DESIGN.md
    USER_GUIDE.md
  evidence/
    TEST_RUN_GREEN.md         Real initial passing test run
    DELIBERATE_RED_RUN.md      Real deliberate failure + fix
    AI_CHANGE_LOOP.md          Real Stage 3 build/test/fail/fix/pass loop
  presentation/
    DECK.md
  video/
    DEMO_SCRIPT.md
```

## 8. Prerequisites

* Python 3.10+
* pip
* (for Playwright tests) enough disk space for a Chromium download

## 9. Installation

```bash
git clone <this-repo-url>
cd campus-canteen
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 10. Database setup

No manual setup step needed — the database is created and seeded
automatically the first time you run the app or the test suite
(`models.init_db()` + `models.seed_menu()`). If you want to reset it from
scratch:

```bash
rm -f canteen.db
python3 -c "from models import init_db, seed_menu; init_db(); seed_menu()"
```

## 11. How to run the application

```bash
python3 app.py
```

Then open **http://127.0.0.1:5000** in a browser. Stop it with `Ctrl+C`.

## 12. How to run tests

On a machine with internet access (recommended — this runs the real
pytest):

```bash
pip install -r requirements.txt
rm -f canteen.db
pytest tests/ -v
```

## 13. How to install Playwright browsers

```bash
playwright install chromium
```

## 14. Why `run_tests.py` exists (read this before judging test evidence)

The machine this project was built and tested on has **no internet
access**, so `pip install pytest` failed outright — there was no package
index to install from. Rather than fabricate pytest-style output, I wrote:

* `shim/pytest.py` — a small local module implementing only the pieces of
  pytest's API this project's tests actually use: `@pytest.fixture` and
  `pytest.raises`.
* `run_tests.py` — a small runner that discovers `tests/test_*.py`,
  resolves fixture arguments by name (including fixtures that depend on
  other fixtures, like `menu_ids` depending on `client`), runs every
  `test_*` function, and prints real `PASSED`/`FAILED` lines and a
  summary, exiting non-zero on any failure — same convention as pytest.

**The test files themselves (`test_checkout.py`, `test_discount.py`,
`test_e2e.py`) are ordinary, unmodified pytest syntax.** On a machine with
internet access, section 12's commands (`pip install -r requirements.txt`
then `pytest tests/ -v`) run the exact same files with the real pytest —
nothing in the test files needs to change. `run_tests.py` was only ever a
stand-in for the sandbox that built this project, and it's included in the
repo for transparency, not as a replacement for real pytest.

To run tests the same way they were run during development (no internet
required):

```bash
rm -f canteen.db
python3 run_tests.py
```

## 15. Test strategy

`test_checkout.py` covers happy path, edge cases, invalid inputs, and
security/correctness for the core checkout flow (24 tests). `test_discount.py`
covers the student discount feature specifically (9 tests): below/exactly-at/
above the ₹200 threshold, multi-item orders, and that a client can't inject
its own discount value. `test_e2e.py` (4 tests) drives a real Chromium
browser against a real running Flask server to verify the actual page, not
just the API. 38 tests total. Full detail in `docs/DESIGN.md`.

## 16. Deliberate red-run procedure

A flat Rs.5 was deliberately added to every order's total, the test suite
was run and genuinely failed (5 of 29 tests, all and only the ones that
check an exact `total` value), the bug was reverted, and the suite was
confirmed green again. Full real output in `evidence/DELIBERATE_RED_RUN.md`.

## 17. AI change-loop summary

The student discount feature was added, the existing suite was re-run
(still 29/29 — none of those tests happened to assert `total` on an
order ≥ ₹200), 9 new discount-specific tests were added per the spec, and
the very first run of those new tests genuinely failed on the exact-₹200
boundary case (an `>` vs `>=` bug). That was diagnosed, fixed with a
one-character change, and the full suite passed 38/38. Full real output
and analysis in `evidence/AI_CHANGE_LOOP.md`.

## 18. Security considerations

Server-side price/discount calculation, parameterized SQL everywhere, no
hardcoded secrets, generic error responses that never leak SQL errors or
stack traces, input length/type limits. Full detail in
`docs/ARCHITECTURE.md`.

## 19. AI tools used

* **Claude (Anthropic)** — architecture and business-rule design, writing
  `app.py`/`models.py`/frontend, writing the pytest-style test suite,
  running the full build/test/break/fix/retest loop described in
  `evidence/`, and writing this documentation set.

No other AI tools were used in building this project.

## 20. Limitations

* No authentication — anyone can place an order under any name. Not
  needed for the scope of this assessment (a walk-up canteen counter),
  but would need to be added for a system that has to tie orders to real
  accounts.
* No order cancellation, editing, or refund flow — an order, once placed,
  is final. Out of scope for this assessment's single required
  functionality.
* No admin screen for managing menu items/stock — the menu is seeded via
  `models.seed_menu()`. Editing it currently means editing that function
  or the database directly.
* SQLite is fine for this scope but would need to move to a proper
  client-server database under real concurrent load from many counters at
  once.
* `run_tests.py`/`shim/pytest.py` are a build-environment workaround
  (see section 14), not a permanent replacement for real pytest.

## 21. Future improvements

* An admin view for adding/editing/deactivating menu items and adjusting
  stock without touching code.
* Order history lookup by customer name or order ID.
* A receipt/print view for a placed order.
* Rate limiting on `/api/checkout` if this were ever exposed beyond a
  single trusted counter.
