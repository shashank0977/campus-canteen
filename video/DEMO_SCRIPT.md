# DEMO_SCRIPT.md — 5 Minute Demo

**Done by: Billa Shashank**

Target total length: ~5 minutes. Times below are guides, not hard cuts.

## First 2 minutes — talk, no screen action needed yet

**0:00–0:30 — The problem**
"A canteen checkout looks simple, but it has real ways to fail: selling
more of an item than exists, trusting whatever price the browser sends,
or one bad item in a cart corrupting stock for the rest of the order. I
built one functionality — placing an order — and implemented it
completely, including all of that."

**0:30–1:00 — What was built**
"Campus Canteen Checkout System: Flask backend, SQLite database, vanilla
JS frontend. Browse the menu, enter your name, pick items and quantities,
check out, and see your order ID, subtotal, student discount, and total —
all computed by the server, never trusted from the browser."

**1:00–1:30 — Architecture**
"One route file owns the checkout logic. One function,
`process_checkout`, does all the pricing, discount, and stock work inside
a single database transaction, so a failure partway through an order
never leaves stock partially reduced. Prices always come from the
database — the client can send whatever it wants in a price field, and
it's ignored."

**1:30–2:00 — Testing approach and why the business rules matter**
"38 tests: happy path, edge cases, invalid inputs, and security checks —
things like 'can the client override the price,' 'does a duplicate item
get rejected,' 'does an order with one bad item still commit the good
item's stock reduction.' That last one matters specifically because a
multi-item cart is exactly where a naive implementation would partially
succeed."

## Next 3 minutes — live demo

**2:00–2:20 — Open application**
Run `python3 app.py`, open `http://127.0.0.1:5000`.

**2:20–2:40 — Show menu**
Point out prices and stock counts on screen.

**2:40–3:10 — Place a valid order**
Enter a name, select 2–3 items with quantities, click Place Order. Show
the order ID, subtotal, discount (0 if under ₹200), total appearing.

**3:10–3:30 — Show the total**
Point out subtotal vs. total explicitly.

**3:30–3:50 — Demonstrate invalid input**
Leave name blank, or set a quantity to 11, click Place Order, show the
specific error message returned.

**3:50–4:10 — Show the test suite**
Run `python3 run_tests.py` (or `pytest tests/ -v` if on a machine with
internet access), show the real PASSED lines and the final `38 passed`
summary.

**4:10–4:25 — Show the deliberate red run**
Open `evidence/DELIBERATE_RED_RUN.md`, walk through the injected bug, the
real failure output (5 failed), and the fix.

**4:25–4:40 — Show the AI change-loop evidence**
Open `evidence/AI_CHANGE_LOOP.md`, walk through: feature request → first
implementation → existing tests still passed → new discount tests added →
real failure on the exact-₹200 boundary → root cause → one-line fix →
38/38 green.

**4:40–4:55 — Demonstrate the student discount live**
Place an order totaling ≥ ₹200 (e.g. 3x Veg Biryani at ₹90 = ₹270), show
the 10% discount and reduced total appear on screen.

**4:55–5:00 — Run final tests**
Run `python3 run_tests.py` one more time, show `38 passed, 0 failed` as
the closing shot.
