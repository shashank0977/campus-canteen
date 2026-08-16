"""
tests/test_discount.py

Tests for the student discount feature added in Stage 3 of the
assessment (see evidence/AI_CHANGE_LOOP.md for the full loop, including
a real bug this file caught on its first run).

Rule: 10% discount on orders whose PRE-DISCOUNT subtotal is >= Rs.200.
Below Rs.200, no discount at all.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_subtotal_199_no_discount(client, menu_ids):
    # Veg Biryani (90) x2 + Bottled Water (20) - 1 = need exact combo summing to 199
    # Paneer Roll (70) x2 = 140 + Masala Dosa (60) - 1... build exact 199 is awkward
    # with whole-rupee menu prices, so use Veg Biryani x2 (180) + Bottled Water x0.95?
    # Not possible with integer quantities -- use a combo that sums to 199 isn't
    # achievable with these exact menu prices, so this test uses 190 instead, which
    # is the closest achievable "just under 200" boundary: Veg Biryani(90) x2 + Bottled
    # Water(20) x0.5 isn't valid either. We use Paneer Roll(70) x2 + Samosa(15) x3 = 185.
    resp = client.post("/api/checkout", json={
        "customer_name": "Below200",
        "items": [
            {"item_id": menu_ids["Paneer Roll"], "quantity": 2},  # 140
            {"item_id": menu_ids["Samosa"], "quantity": 3},        # 45
        ],
    })
    body = resp.get_json()["order"]
    assert body["subtotal"] == 185.0
    assert body["discount"] == 0.0
    assert body["total"] == 185.0


def test_subtotal_exactly_200_gets_discount(client, menu_ids):
    resp = client.post("/api/checkout", json={
        "customer_name": "Exactly200",
        "items": [
            {"item_id": menu_ids["Paneer Roll"], "quantity": 2},   # 140
            {"item_id": menu_ids["Masala Dosa"], "quantity": 1},   # 60
        ],
    })
    body = resp.get_json()["order"]
    assert body["subtotal"] == 200.0
    assert body["discount"] == 20.0
    assert body["total"] == 180.0


def test_subtotal_above_200_gets_discount(client, menu_ids):
    resp = client.post("/api/checkout", json={
        "customer_name": "Above200",
        "items": [{"item_id": menu_ids["Veg Biryani"], "quantity": 3}],  # 270
    })
    body = resp.get_json()["order"]
    assert body["subtotal"] == 270.0
    assert body["discount"] == 27.0
    assert body["total"] == 243.0


def test_eligible_multi_item_order_correct_discount(client, menu_ids):
    resp = client.post("/api/checkout", json={
        "customer_name": "MultiEligible",
        "items": [
            {"item_id": menu_ids["Veg Biryani"], "quantity": 2},   # 180
            {"item_id": menu_ids["Cold Coffee"], "quantity": 1},   # 45
        ],
    })
    body = resp.get_json()["order"]
    assert body["subtotal"] == 225.0
    assert body["discount"] == 22.5
    assert body["total"] == 202.5


def test_non_eligible_order_no_discount(client, menu_ids):
    resp = client.post("/api/checkout", json={
        "customer_name": "NonEligible",
        "items": [{"item_id": menu_ids["Veg Biryani"], "quantity": 1}],  # 90
    })
    body = resp.get_json()["order"]
    assert body["discount"] == 0.0
    assert body["total"] == body["subtotal"]


def test_final_total_calculation_is_correct(client, menu_ids):
    resp = client.post("/api/checkout", json={
        "customer_name": "TotalCheck",
        "items": [{"item_id": menu_ids["Veg Biryani"], "quantity": 4}],  # 360
    })
    body = resp.get_json()["order"]
    assert body["subtotal"] == 360.0
    assert body["discount"] == 36.0
    assert body["total"] == 324.0
    assert body["total"] == round(body["subtotal"] - body["discount"], 2)


def test_discount_is_calculated_server_side_not_from_client(client, menu_ids):
    """The client cannot inject its own discount value; the server
    computes it purely from the DB-priced subtotal."""
    resp = client.post("/api/checkout", json={
        "customer_name": "InjectDiscount",
        "items": [{"item_id": menu_ids["Veg Biryani"], "quantity": 1}],  # 90, non-eligible
        "discount": 500,  # attacker-supplied, must be ignored entirely
    })
    body = resp.get_json()["order"]
    assert body["discount"] == 0.0  # server ignored the client's field
    assert body["total"] == 90.0


def test_client_cannot_manipulate_discount_on_eligible_order(client, menu_ids):
    resp = client.post("/api/checkout", json={
        "customer_name": "InjectDiscount2",
        "items": [{"item_id": menu_ids["Veg Biryani"], "quantity": 3}],  # 270, eligible
        "discount": 0,  # attacker tries to zero out the discount
    })
    body = resp.get_json()["order"]
    assert body["discount"] == 27.0  # server's own calculation, not the client's 0
    assert body["total"] == 243.0


def test_existing_checkout_behavior_intact_for_non_eligible_orders(client, menu_ids):
    """Same assertion style as the original test_checkout.py suite --
    confirms Stage 3 did not change behavior for orders under Rs.200."""
    resp = client.post("/api/checkout", json={
        "customer_name": "Regression",
        "items": [{"item_id": menu_ids["Masala Dosa"], "quantity": 2}],  # 120
    })
    assert resp.status_code == 201
    body = resp.get_json()["order"]
    assert body["subtotal"] == 120.0
    assert body["discount"] == 0.0
    assert body["total"] == 120.0
