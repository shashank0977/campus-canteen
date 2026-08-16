# TEST_RUN_GREEN.md — Initial Passing Test Run

**Done by: Billa Shashank**

This is the real output of the test suite running against the original
application (Stage 1), before the student discount feature (Stage 3) was
added. 24 API/business-rule tests (`test_checkout.py`) + 4 real-browser
Playwright tests (`test_e2e.py`) = 29 tests.

## Why `run_tests.py` instead of the `pytest` command

The machine I built this on has no internet access, so `pip install pytest`
could not run. I did not want to fabricate pytest-looking output, so instead
I wrote `shim/pytest.py` (implements the tiny subset of the pytest API this
project actually uses — `@pytest.fixture` and `pytest.raises`) and
`run_tests.py` (discovers `tests/test_*.py`, resolves fixtures, runs every
`test_*` function, and reports real PASSED/FAILED per test). The test files
themselves (`test_checkout.py`, `test_discount.py`, `test_e2e.py`) are
ordinary, unmodified pytest syntax — on any machine with internet access,
`pip install -r requirements.txt && pytest tests/ -v` runs the exact same
files with real pytest, no changes needed. I explain this in more detail in
`README.md` under "Why run_tests.py exists."

## Command

```
cd campus-canteen
rm -f canteen.db
python3 run_tests.py
```

## Actual output (captured, unedited)

```
collected test files: ['test_checkout.py', 'test_e2e.py']

PASSED  test_checkout.py::test_valid_single_item_order
PASSED  test_checkout.py::test_valid_multi_item_order
PASSED  test_checkout.py::test_correct_subtotal_and_total
PASSED  test_checkout.py::test_successful_order_creation_returns_order_id
PASSED  test_checkout.py::test_stock_reduced_after_successful_order
PASSED  test_checkout.py::test_quantity_equals_one
PASSED  test_checkout.py::test_quantity_equals_ten
PASSED  test_checkout.py::test_quantity_equal_to_available_stock
PASSED  test_checkout.py::test_minimum_order_value_boundary_exact_50
PASSED  test_checkout.py::test_multiple_menu_items_in_one_order
PASSED  test_checkout.py::test_empty_cart_rejected
PASSED  test_checkout.py::test_insufficient_stock_rejected
PASSED  test_checkout.py::test_missing_customer_name
PASSED  test_checkout.py::test_excessively_long_customer_name
PASSED  test_checkout.py::test_zero_quantity_rejected
PASSED  test_checkout.py::test_negative_quantity_rejected
PASSED  test_checkout.py::test_quantity_greater_than_ten_rejected
PASSED  test_checkout.py::test_non_integer_quantity_rejected
PASSED  test_checkout.py::test_unknown_menu_item_rejected
PASSED  test_checkout.py::test_inactive_menu_item_rejected
PASSED  test_checkout.py::test_duplicate_menu_item_rejected
PASSED  test_checkout.py::test_client_supplied_price_is_ignored
PASSED  test_checkout.py::test_client_supplied_total_is_ignored
PASSED  test_checkout.py::test_invalid_input_does_not_reduce_stock
PASSED  test_checkout.py::test_failed_multi_item_order_does_not_partially_reduce_stock
PASSED  test_e2e.py::test_place_valid_order_through_ui
PASSED  test_e2e.py::test_invalid_order_shows_error_in_ui
PASSED  test_e2e.py::test_below_minimum_order_shows_error_in_ui
PASSED  test_e2e.py::test_menu_renders_all_active_items

29 passed, 0 failed in 4.50s
```

(Werkzeug per-request log lines like `127.0.0.1 - - [...] "GET / HTTP/1.1" 200 -`
were interleaved in the raw output because the Playwright tests hit a real
running server — they're omitted here for readability, but nothing was
removed from the PASSED/FAILED lines or the summary count.)

## What this proves

* Every business rule listed in the assessment (happy path, edge cases,
  invalid inputs, security/correctness) is enforced correctly by the
  original application.
* The Playwright tests are real browser tests against a real HTTP server
  (`tests/conftest.py::live_server` starts Flask on a background thread with
  a real socket on port 5055) — not a mock, not the Flask test client.
