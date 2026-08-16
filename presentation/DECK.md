# DECK.md — Campus Canteen Checkout System

**Done by: Billa Shashank**

---

## Slide 1 — Problem

* A canteen checkout looks simple but has real failure modes: overselling
  stock, trusting a client-supplied price, letting one bad item in a cart
  corrupt the whole order's stock.
* Getting validation and stock correctness wrong is the difference between
  "the demo works" and "this would actually break at the counter."

---

## Slide 2 — Solution

* One functionality, fully implemented: place a canteen order.
* Menu browsing, name entry, item/quantity selection, server-validated
  checkout, order ID, subtotal, student discount, total.
* 17 explicit business rules enforced server-side — not just "it works
  for the happy path."

---

## Slide 3 — Architecture

* Frontend: plain HTML/CSS/JS — collects input, renders whatever the
  server returns, computes nothing itself.
* Backend: Flask, one route file, one business-logic function
  (`process_checkout`) that owns pricing, discount, and stock rules.
* Database: SQLite, raw parameterized SQL, one transaction per order.
* Test layer: pytest-style API tests + Playwright browser tests.

---

## Slide 4 — QA Strategy

* Happy path: single/multi-item orders, correct subtotal/total, stock
  reduction.
* Edge cases: qty=1, qty=10, qty=exact stock, exact ₹50 minimum, empty
  cart, insufficient stock.
* Invalid inputs: missing/long name, zero/negative/non-integer/>10
  quantity, unknown/inactive/duplicate item.
* Security/correctness: client-supplied price/discount/total ignored,
  invalid orders never touch stock, failed multi-item orders don't
  partially reduce stock.
* 38 tests total across `test_checkout.py`, `test_discount.py`,
  `test_e2e.py`.

---

## Slide 5 — Deliberate Red Run

* Injected a real bug: `total = subtotal - discount + 5` (flat Rs.5
  error).
* Ran the suite: 5 of 29 tests genuinely failed — exactly the tests that
  assert an exact `total` value, nothing else.
* Proved the suite checks real numeric correctness, not just status
  codes. Reverted the bug, confirmed 29/29 green again.

---

## Slide 6 — AI Change Loop

* Feature request: 10% student discount for subtotal ≥ ₹200, server-side,
  shown in the API/UI, no effect below ₹200.
* Implemented `compute_student_discount()`, wired into checkout.
* Existing 29 tests still passed — but that didn't prove the feature
  worked, since none of them checked `total` on a ≥₹200 order.
* Added 9 targeted discount tests → first run found a real bug: exact
  ₹200 got no discount (`>` instead of `>=`).
* Diagnosed, fixed with a one-character change, full suite passed 38/38.

---

## Slide 7 — Demo & Lessons

* Working application: menu → order → subtotal/discount/total →
  validation errors.
* Key decisions: one transaction per order, price/discount computed only
  from server data, discount logic isolated in one pure function.
* Limitations: no auth, no order history/admin UI, SQLite not built for
  high concurrent write load.
* Lesson: "at least X" requirements need an explicit boundary-value test,
  or an off-by-one ships silently — the existing suite passing after the
  feature was added was not, by itself, proof the feature was correct.
