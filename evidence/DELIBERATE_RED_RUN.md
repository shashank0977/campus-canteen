# DELIBERATE_RED_RUN.md — Deliberate Failure Demonstration

**Done by: Billa Shashank**

## What was deliberately broken

In `app.py`, inside `process_checkout()`, the total calculation was changed
from:

```python
discount = 0.0
total = round(subtotal - discount, 2)
```

to:

```python
discount = 0.0
total = round(subtotal - discount + 5, 2)  # DELIBERATE BUG for Stage 2 red run
```

This adds a flat Rs.5 to every order's total — a realistic type of bug
(e.g. a stray fee, a copy-paste mistake from a tax calculation elsewhere).

## Why this bug was chosen

The assessment specifically suggests "an incorrect total calculation" as
the example defect, and it's a good one to prove the test suite is real:
it doesn't change status codes or error messages, so any test suite that
only checks `resp.status_code == 201` would miss it completely. It only
gets caught by tests that assert the *exact numeric value* of `total`,
which is what a genuinely useful test suite has to do for a checkout
system.

## Command used

```
cd campus-canteen
rm -f canteen.db
python3 run_tests.py
```

## Actual failure output (captured, unedited)

```
FAILED  test_checkout.py::test_valid_single_item_order
FAILED  test_checkout.py::test_valid_multi_item_order
FAILED  test_checkout.py::test_correct_subtotal_and_total
PASSED  test_checkout.py::test_successful_order_creation_returns_order_id
PASSED  test_checkout.py::test_stock_reduced_after_successful_order
... (19 other checkout tests still passed, listed in full in the raw log)
FAILED  test_checkout.py::test_client_supplied_total_is_ignored
FAILED  test_e2e.py::test_place_valid_order_through_ui
PASSED  test_e2e.py::test_invalid_order_shows_error_in_ui
PASSED  test_e2e.py::test_below_minimum_order_shows_error_in_ui
PASSED  test_e2e.py::test_menu_renders_all_active_items

=================== FAILURES ===================

----- test_checkout.py::test_valid_single_item_order -----
Traceback (most recent call last):
  File "/home/claude/campus-canteen/run_tests.py", line 117, in run
    func(**kwargs)
  File "/home/claude/campus-canteen/tests/test_checkout.py", line 49, in test_valid_single_item_order
    assert body["order"]["total"] == 120.0
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError


----- test_checkout.py::test_valid_multi_item_order -----
Traceback (most recent call last):
  File "/home/claude/campus-canteen/run_tests.py", line 117, in run
    func(**kwargs)
  File "/home/claude/campus-canteen/tests/test_checkout.py", line 64, in test_valid_multi_item_order
    assert body["total"] == 125.0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError


----- test_checkout.py::test_correct_subtotal_and_total -----
Traceback (most recent call last):
  File "/home/claude/campus-canteen/run_tests.py", line 117, in run
    func(**kwargs)
  File "/home/claude/campus-canteen/tests/test_checkout.py", line 75, in test_correct_subtotal_and_total
    assert body["total"] == 70.0
           ^^^^^^^^^^^^^^^^^^^^^
AssertionError


----- test_checkout.py::test_client_supplied_total_is_ignored -----
Traceback (most recent call last):
  File "/home/claude/campus-canteen/run_tests.py", line 117, in run
    func(**kwargs)
  File "/home/claude/campus-canteen/tests/test_checkout.py", line 276, in test_client_supplied_total_is_ignored
    assert resp.get_json()["order"]["total"] == 90.0
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError


----- test_e2e.py::test_place_valid_order_through_ui -----
Traceback (most recent call last):
  File "/home/claude/campus-canteen/run_tests.py", line 117, in run
    func(**kwargs)
  File "/home/claude/campus-canteen/tests/test_e2e.py", line 36, in test_place_valid_order_through_ui
    assert "120.00" in total_text
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError


24 passed, 5 failed in 4.42s
```

## What the failure proved

* 5 of 29 tests failed — every single one of them was a test that checks
  the exact `total` value. Every test that only checks subtotal, stock,
  status codes, or error messages kept passing, which is expected because
  those code paths weren't touched.
* This confirms the test suite is actually exercising real behavior and
  not just mirroring the implementation — a bug that changes one specific
  number was caught by exactly the tests that check that number, and only
  those tests.
* It also proves the Playwright browser test (`test_place_valid_order_through_ui`)
  is reading the real rendered total off the page, not a mocked value —
  it failed because the page genuinely displayed "125.00" instead of "120.00".

## How it was fixed

The bug was reverted by removing `+ 5` from the total calculation:

```python
discount = 0.0
total = round(subtotal - discount, 2)
```

## Restore confirmation

```
cd campus-canteen
rm -f canteen.db
python3 run_tests.py
```

```
29 passed, 0 failed in 4.44s
```

The application was back to the original, correct state before Stage 3
(the AI change loop / student discount feature) began.
