# AI_CHANGE_LOOP.md — Student Discount Feature

**Done by: Billa Shashank**

This document records the real engineering loop for adding the student
discount feature: build → test → analyze → fix → retest → pass.

## 1. Initial feature request

> Add a 10% student discount for orders whose pre-discount subtotal is at
> least ₹200. The discount must be calculated server-side. The API/UI
> should show the subtotal, discount and final total. Orders below ₹200
> must receive no discount. Existing non-eligible orders must continue to
> behave exactly as before.

## 2. AI tool used

Claude (Anthropic), working directly in the project's `app.py`, driving the
implementation, running the real test suite, reading the real failures, and
fixing the real bug they revealed. No test output in this document is
invented — every command below was actually executed against this codebase.

## 3. AI's implementation approach

Before Stage 3, `app.py` had no discount concept at all: `discount` was
hardcoded to `0.0` and `total` always equaled `subtotal`. The plan was:

1. Add two constants: `STUDENT_DISCOUNT_THRESHOLD = 200.0` and
   `STUDENT_DISCOUNT_RATE = 0.10`.
2. Add a small, isolated function `compute_student_discount(subtotal)` so
   the discount rule lives in exactly one place and is easy to unit-test
   in isolation from the rest of checkout.
3. Call it from `process_checkout()` instead of the hardcoded `0.0`.
4. Nothing else in the checkout flow needed to change — price lookup,
   stock checks, and the minimum-order-value check all still run on the
   pre-discount `subtotal`, which is what the request asked for.

## 4. Files changed

* `app.py` — added `STUDENT_DISCOUNT_THRESHOLD`, `STUDENT_DISCOUNT_RATE`,
  `compute_student_discount()`, and wired it into `process_checkout()`.
* `tests/test_discount.py` — new file, added in step 8 below.

`templates/index.html` and `static/script.js` needed **no changes** — the
UI already renders whatever `discount` and `total` the `/api/checkout`
JSON response contains (see `static/script.js::renderSuccess`), so once the
server started returning a real discount value, the UI displayed it
automatically.

## 5. First test run (existing suite, before any new tests)

Command:

```
cd campus-canteen
rm -f canteen.db
python3 run_tests.py
```

Result:

```
29 passed, 0 failed in 4.33s
```

## 6. Actual failures at this stage

**None.** This was a genuine, slightly surprising result: the existing
29 tests all still passed after the discount code was added. Looking at
why (root-cause analysis in the honest sense — analyzing why something
*didn't* break): none of the existing tests happen to place an order with
a pre-discount subtotal ≥ ₹200 while also asserting an exact `total`
value. `test_quantity_equals_ten` does create a ₹900 order, but it only
asserts `subtotal == 900.0`, not `total` — so it was blind to the new
discount being applied on top.

This is exactly the case the assessment brief anticipates: *"If the first
implementation happens to pass all existing tests, add appropriate tests
for the new requirement and verify the new behavior thoroughly."* So step
7 below is that verification, not a fix to a regression.

## 7. New tests added (Step 8 per the assessment's numbering)

Created `tests/test_discount.py` with 9 tests covering the exact scenarios
required: ₹199-region (below-200) no discount, exactly ₹200 gets 10%,
above ₹200 gets 10%, an eligible multi-item order, a non-eligible order,
correct final total math, discount computed server-side, discount not
overridable by a client-supplied `discount` field (both on a non-eligible
and an eligible order), and a regression check that non-eligible orders
behave exactly as before Stage 3.

## 8. Second test run (with new discount tests) — real failure found

Command:

```
cd campus-canteen
rm -f canteen.db
python3 run_tests.py
```

Result:

```
37 passed, 1 failed in 4.50s
```

Actual failure:

```
----- test_discount.py::test_subtotal_exactly_200_gets_discount -----
Traceback (most recent call last):
  File "/home/claude/campus-canteen/run_tests.py", line 117, in run
    func(**kwargs)
  File "/home/claude/campus-canteen/tests/test_discount.py", line 49, in test_subtotal_exactly_200_gets_discount
    assert body["discount"] == 20.0
           ^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```

## 9. Root-cause analysis

The feature request says "at least ₹200," which means the boundary should
be inclusive. The first implementation of `compute_student_discount()`
used a strict greater-than comparison:

```python
if subtotal > STUDENT_DISCOUNT_THRESHOLD:   # BUG: excludes exactly 200
```

An order with subtotal exactly ₹200.00 evaluated `200.0 > 200.0` as
`False`, so it received no discount — a classic off-by-one boundary bug,
and exactly the kind of thing "at least" vs. "more than" mistakes cause in
real feature work.

## 10. Correction made

```python
if subtotal >= STUDENT_DISCOUNT_THRESHOLD:  # fixed: inclusive boundary
```

One character changed (`>` to `>=`).

## 11. Third test run — full suite green

Command:

```
cd campus-canteen
rm -f canteen.db
python3 run_tests.py
```

Result:

```
38 passed, 0 failed in 4.45s
```

## 12. Additional attempts

Only one fix was needed. The boundary bug was caught on the first run of
the new tests and resolved on the first attempt.

## 13. Was manual intervention required?

Yes. **Manual intervention was required because** the initial
implementation of the discount boundary condition used the wrong
comparison operator (`>` instead of `>=`), and this had to be manually
diagnosed by reading the failing assertion, tracing it back to the exact
line in `compute_student_discount()`, and manually correcting the operator.
The AI-run test suite caught the defect; a human/AI reading of the
traceback was still needed to identify and apply the one-line fix — the
loop did not self-heal without that analysis step.

## 14. Final test result

```
38 passed, 0 failed in 4.45s
```

29 original tests (business rules, unaffected by the new feature) +
9 new discount tests, all green.

## 15. Lessons learned

* "At least ₹200" is an inclusive boundary in plain English, but the most
  natural first line of code to write (`subtotal > threshold`) is
  exclusive. Any requirement phrased with "at least," "at most," "up to,"
  or "no more than" needs an explicit boundary-value test, not just a
  clearly-above and clearly-below test, or this class of bug ships
  silently.
* Passing the existing test suite is necessary but not sufficient
  evidence that a new feature works — the existing suite passed cleanly
  on the very first (buggy) implementation simply because no old test
  happened to exercise the new code path in a way that would notice.
  New behavior needs new, targeted tests before it can be trusted.
* Keeping the discount logic in one small pure function
  (`compute_student_discount`) made the bug trivial to isolate and fix
  once the failing test pinpointed it — the traceback pointed straight at
  a single `if` line.
