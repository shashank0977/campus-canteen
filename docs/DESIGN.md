# DESIGN.md

**Done by: Billa Shashank**

## Data model

```
menu_items
  id            INTEGER PRIMARY KEY AUTOINCREMENT
  name          TEXT NOT NULL UNIQUE
  price         REAL NOT NULL CHECK (price > 0)
  stock         INTEGER NOT NULL CHECK (stock >= 0)
  active        INTEGER NOT NULL DEFAULT 1

orders
  id             INTEGER PRIMARY KEY AUTOINCREMENT
  customer_name  TEXT NOT NULL
  subtotal       REAL NOT NULL
  discount       REAL NOT NULL DEFAULT 0
  total          REAL NOT NULL
  created_at     TEXT NOT NULL DEFAULT (datetime('now'))

order_items
  id             INTEGER PRIMARY KEY AUTOINCREMENT
  order_id       INTEGER NOT NULL  -> orders.id
  menu_item_id   INTEGER NOT NULL  -> menu_items.id
  quantity       INTEGER NOT NULL CHECK (quantity > 0)
  unit_price     REAL NOT NULL
```

## Relationships

* `orders` 1 → many `order_items` (one order can contain several distinct
  menu items).
* `menu_items` 1 → many `order_items` (a menu item can appear in many
  orders over time).
* `order_items.unit_price` is a **copy** of `menu_items.price` at the
  moment the order was placed, not a live foreign-key lookup. This is
  deliberate: if the canteen changes a price tomorrow, an order placed
  today must still show what the customer actually paid. Re-deriving the
  price from today's `menu_items` row would silently rewrite history.

## Checkout flow

```
POST /api/checkout  { customer_name, items: [{item_id, quantity}, ...] }
        |
        v
validate_customer_name()        <- rejects empty / too-long names
validate_items_payload()        <- rejects empty list, bad types, dup ids,
                                    out-of-range quantities
        |
        v
BEGIN transaction
  for each item:
    look up menu_items row by id
    exists?      -> else raise OrderError
    active?      -> else raise OrderError
    qty <= stock? -> else raise OrderError
    accumulate subtotal using DB price (not client price)
  subtotal >= Rs.50?  -> else raise OrderError
  discount = compute_student_discount(subtotal)
  total = subtotal - discount
  INSERT orders row
  for each item:
    INSERT order_items row
    UPDATE menu_items SET stock = stock - quantity
COMMIT (or ROLLBACK if any step above raised)
        |
        v
200-family JSON response: { order_id, items[], subtotal, discount, total }
```

Every read used for pricing/validation and every write happens inside the
**same** `db_transaction()` block. That's what makes rules #13 and #14
(stock only reduced after a valid order, and the whole thing is
transactional) actually true rather than just documented.

## Validation flow

Validation happens in two separate stages on purpose:

1. **Shape/type validation** (`validate_customer_name`,
   `validate_items_payload`) — runs before any database connection is
   opened. This layer only knows about JSON types: is the name a
   non-empty string under 60 chars, is `items` a non-empty list, is each
   `quantity` a true integer between 1 and 10, are there duplicate
   `item_id`s. None of this needs the database.
2. **Business/data validation** (inside `process_checkout`'s transaction)
   — does this `item_id` actually exist, is it active, is there enough
   stock, does the priced subtotal clear the ₹50 minimum. This layer
   needs a live read of `menu_items`, so it has to run inside the
   transaction where the rest of the order-writing happens.

Splitting it this way means a malformed request (wrong JSON shape) never
even opens a database connection, and a request that's well-formed but
factually wrong (unknown item, insufficient stock) is caught before a
single row is written.

## API / interface design

One page (`GET /`), one read endpoint (`GET /api/menu`), one write
endpoint (`POST /api/checkout`). No REST-y resource hierarchy
(`/orders/:id`, `/menu/:id`, etc.) because nothing in the assessment scope
needs to read back an individual past order or edit a menu item through
the API — adding those routes would be scope creep with no test coverage
behind them.

`POST /api/checkout` request body:

```json
{ "customer_name": "Shashank", "items": [ {"item_id": 2, "quantity": 2} ] }
```

Success response (`201`):

```json
{
  "success": true,
  "order": {
    "order_id": 7,
    "customer_name": "Shashank",
    "items": [ {"name": "Masala Dosa", "quantity": 2, "unit_price": 60.0, "line_total": 120.0} ],
    "subtotal": 120.0,
    "discount": 0.0,
    "total": 120.0
  }
}
```

Error response (`400`):

```json
{ "success": false, "error": "Minimum order value is Rs.50.00 (current subtotal: Rs.15.00)." }
```

## Error handling

A single custom exception, `OrderError`, carries a user-safe message and
an HTTP status code (defaults to 400). It's raised anywhere in validation
or `process_checkout`, and caught in exactly one place —
`api_checkout()` — which converts it into the JSON error shape above.
This means every business-rule violation, no matter where it's detected,
produces a consistent response shape.

A second, broader catch — `except sqlite3.Error` — sits around the same
call, so an unexpected database-level failure (disk full, corrupted file,
etc.) still returns a generic 500 JSON error instead of leaking a raw
traceback or SQL error text to the browser (rule #16).

## Transaction behavior

`models.db_transaction()` is a context manager: it opens a connection,
`yield`s it, commits on a clean exit, and rolls back on any exception
before re-raising. `process_checkout()` uses exactly one
`db_transaction()` block for the entire order — every menu-item lookup,
every stock check, the `orders` insert, every `order_items` insert, and
every stock decrement happen inside that one block. If item 3 of a
4-item order fails a check, items 1 and 2 are never actually committed,
because nothing commits until the whole block finishes without raising.

## Discount logic

`compute_student_discount(subtotal)` is a small, pure function: given a
pre-discount subtotal, return the discount amount. 10% if
`subtotal >= 200`, else `0`. It's deliberately kept separate from
`process_checkout()` so it has a single, obvious responsibility and can be
reasoned about (and tested) independently of price lookups, stock checks,
or persistence. See `evidence/AI_CHANGE_LOOP.md` for the real bug this
separation helped catch and fix quickly (an off-by-one on the ₹200
boundary).

## Test strategy

* `tests/test_checkout.py` — business rules and API-level correctness,
  using Flask's test client (no real network, no browser, fast).
  Organized into the same four groups the assessment brief asks for:
  happy path, edge cases, invalid inputs, security/correctness.
* `tests/test_discount.py` — the student discount feature specifically:
  boundary values (below/exactly-at/above ₹200), multi-item eligible
  orders, non-eligible orders, and that a client cannot inject its own
  discount value.
* `tests/test_e2e.py` — Playwright browser tests against a real running
  Flask server (`live_server` fixture starts it on a background thread).
  These check what actually renders in the DOM, not just what the API
  returns, so a bug in `static/script.js` (not just `app.py`) would also
  be caught.
* Every test resets the database first (`models.reset_db_for_tests()`),
  so tests never depend on execution order or leak stock changes into
  each other.

## Important design decisions

* **One transaction per order, not per row.** Considered doing an
  `UPDATE ... WHERE stock >= ?` per item as a lighter-weight alternative
  to pre-checking stock, but chose the explicit read-then-write approach
  inside one transaction because it gives a specific, useful error
  message ("Only 2 of 'Veg Biryani' left in stock") instead of a generic
  "update affected 0 rows" signal.
* **Discount computed from `subtotal`, not from individual line items.**
  The rule is defined in terms of the whole order's pre-discount value,
  so the function takes the aggregated `subtotal`, not a list of items —
  keeping it a one-argument pure function.
* **`unit_price` copied into `order_items` at order time.** Already
  covered above under Relationships — this is the one place where
  denormalizing (storing a copy instead of just a foreign key) is the
  correct choice, because historical accuracy matters more than avoiding
  duplication here.
