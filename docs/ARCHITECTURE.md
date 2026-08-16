# ARCHITECTURE.md

**Done by: Billa Shashank**

## System overview

The Campus Canteen Checkout System is a small server-rendered web app with
one real job: take a customer's order, validate it against real-world
business rules, price it using data the server controls, and persist it
transactionally. Everything that matters (price, discount, stock,
validity) is decided on the server. The browser is treated as untrusted
input.

## Components

```
Browser (HTML/CSS/vanilla JS)
        |
        |  fetch('/api/checkout', POST JSON)
        v
Flask app (app.py)
   - routes
   - validation (OrderError)
   - process_checkout() -- the one function that owns pricing,
     discount, and stock rules
        |
        v
models.py
   - get_connection() / db_transaction()
   - init_db(), seed_menu()
        |
        v
SQLite (canteen.db)
   - menu_items, orders, order_items
```

There is no separate API layer, service layer, or repository pattern.
For a project this size, that would be extra indirection with no real
payoff — `app.py` holds the routes and business logic, `models.py` holds
the database plumbing. That split is the one abstraction boundary that
actually earns its keep here: it's the difference between "how do I talk
to SQLite" and "what are the rules of a canteen order," and those two
concerns change for different reasons.

## Data flow (a single checkout request)

1. Browser collects `customer_name` and a list of `{item_id, quantity}`
   pairs from the DOM (`static/script.js::collectSelectedItems`) and POSTs
   them as JSON to `/api/checkout`.
2. `api_checkout()` in `app.py` reads the JSON body and hands it to
   `process_checkout()`.
3. `process_checkout()`:
   - validates the customer name and the shape of the items list
     (`validate_customer_name`, `validate_items_payload`) — this is pure
     input validation, no DB access yet.
   - opens **one** database transaction (`db_transaction()`), and inside
     it, for every item: looks up the real row (price, stock, active
     flag) by ID, checks it exists, is active, and has enough stock.
   - only after every item in the order has passed every check does it
     compute the subtotal, check the ₹50 minimum, compute the discount,
     and start writing: insert the `orders` row, insert each
     `order_items` row, and decrement stock.
   - if anything raises partway through (an invalid item, a DB error), the
     `with db_transaction()` block rolls back the whole transaction, so no
     partial state — no stock decremented for only some items — is ever
     committed.
4. The response is a JSON object with the order id, itemized lines,
   subtotal, discount, and total. `static/script.js::renderSuccess` just
   displays whatever numbers came back; it never computes them itself.

## Technology choices and why

* **Flask** — the assessment brief specifically asks for a simple,
  reliable stack. Flask's request/response model maps directly onto "one
  route, one job" without needing an ORM, a settings framework, or a
  plugin system to get in the way of a project this size.
* **SQLite** — a single file, no server process to configure, and
  `sqlite3` is in the Python standard library. For a project whose entire
  read/write pattern is "one small table, occasional writes," a full
  client-server database would be overhead without benefit. SQLite's
  transaction support is exactly what rule #14 (order + stock reduction
  must be transactional) needs.
* **Raw SQL with `?` placeholders instead of an ORM** — every query in
  `models.py`/`app.py` is parameterized, which is what actually prevents
  SQL injection (not the ORM itself). For eight tables' worth of columns
  and four query shapes, an ORM would add a translation layer to explain
  in an interview without adding real safety.
* **Vanilla JS, no frontend framework** — the UI is one page with one
  form and one result panel. React/Vue would add a build step and a
  dependency tree for a page that's a handful of DOM reads and one
  `fetch` call.
* **pytest + Playwright** — pytest for the business-rule/API tests
  (fast, no browser needed, direct assertions on the JSON response), and
  Playwright for a smaller set of true browser tests that verify the
  actual rendered page, not just the API contract. See `README.md` and
  `evidence/` for how these were actually run in the sandbox this project
  was built in (no internet access), and how the test files themselves
  are unmodified, real pytest syntax.

## Database interaction

All reads and writes go through `models.get_connection()` (returns a
`sqlite3.Connection` with `row_factory = sqlite3.Row` so rows can be
accessed by column name) or `models.db_transaction()` (a context manager
that commits on success and rolls back on any exception). `process_checkout()`
is the only function that opens a transaction spanning multiple writes;
every other route does a single read and doesn't need transactional
guarantees beyond what SQLite gives a single statement.

Foreign keys are declared (`order_items.order_id -> orders.id`,
`order_items.menu_item_id -> menu_items.id`) and `PRAGMA foreign_keys = ON`
is set on every connection, since SQLite disables FK enforcement by
default.

## Security considerations

* **Server-side price and discount** — the client never sends a price or
  a discount value that the server trusts. `process_checkout()` reads
  `unit_price` straight from the `menu_items` row for every line item, and
  `compute_student_discount()` is called with the server's own computed
  `subtotal`, never a client-supplied number. `tests/test_checkout.py` and
  `tests/test_discount.py` both include tests that POST a spoofed
  `price`/`total`/`discount` field and assert the server ignored it.
* **Parameterized queries everywhere** — no string formatting or
  concatenation is used to build SQL; every value is passed as a `?`
  placeholder parameter.
* **No secrets in the repo** — there's nothing to authenticate against
  (see "Trade-offs" below for why), so there's no API key, password, or
  token to accidentally commit. `.gitignore` excludes `canteen.db` and
  any `.env` file as a matter of habit, not because one currently exists.
* **Generic error responses** — `OrderError` carries a safe, user-facing
  message, and the one `except sqlite3.Error` catch-all in
  `api_checkout()` returns a generic "something went wrong" message
  instead of the raw exception, so a DB-level failure never leaks table
  names, column names, or a stack trace to the browser.
* **Input length and type limits** — customer name is capped at 60
  characters, quantity is validated to be a true integer between 1 and
  10 (floats like `2.5` and out-of-range values are rejected before they
  ever reach the database).

## Important trade-offs

* **No authentication.** The brief explicitly says not to add auth unless
  it's genuinely needed, and a canteen walk-up order doesn't need a login
  — a real deployment of this exact scope (a shared kiosk, no accounts)
  wouldn't have one either. The trade-off is that anyone can place an
  order under any name; that's an acceptable limitation for the scope of
  this assessment and is called out explicitly in the README's
  Limitations section.
* **SQLite, not Postgres/MySQL.** Fine for a single-process, low-concurrency
  canteen counter. It would not be the right choice for a system with many
  concurrent writers competing for the same stock row under high load —
  SQLite serializes writes at the file level. That's a real limitation,
  not a hidden one.
* **No background job queue, no caching layer.** There's nothing here
  slow enough or asynchronous enough to justify one. Adding either would
  be solving a problem this project doesn't have.
* **Custom offline test runner (`run_tests.py`) instead of real `pytest`
  binary in the build sandbox.** This is a build-environment limitation
  (no internet access for `pip install pytest`), not a design choice —
  fully explained in `README.md` and `evidence/`. The test *files* are
  ordinary pytest syntax and are meant to be run with real pytest once
  installed.
