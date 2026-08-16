"""
app.py

Campus Canteen Checkout System
Done by: Billa Shashank

This file contains the Flask routes and the checkout business logic.
Everything that determines price, discount, and stock lives here on the
server. The frontend only displays what this file computes -- it never
gets to decide a price or a discount.
"""

from flask import Flask, request, jsonify, render_template
from models import get_connection, db_transaction, init_db, seed_menu, DB_PATH
import os
import sqlite3

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Business rule constants
# ---------------------------------------------------------------------------
MAX_NAME_LENGTH = 60
MIN_QUANTITY = 1
MAX_QUANTITY = 10
MIN_ORDER_VALUE = 50.0
MAX_ITEMS_PER_ORDER = 20  # sane upper bound so a request body can't be abused
STUDENT_DISCOUNT_THRESHOLD = 200.0
STUDENT_DISCOUNT_RATE = 0.10


class OrderError(Exception):
    """
    Raised for any business-rule violation. Caught in one place (the
    checkout route) and turned into a clean 400 response. This keeps
    error handling consistent and stops raw exceptions / SQL errors
    from ever reaching the client (business rule #16).
    """

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def validate_customer_name(raw_name):
    if raw_name is None:
        raise OrderError("Customer name is required.")
    name = str(raw_name).strip()
    if not name:
        raise OrderError("Customer name is required.")
    if len(name) > MAX_NAME_LENGTH:
        raise OrderError(f"Customer name must be {MAX_NAME_LENGTH} characters or fewer.")
    return name


def validate_items_payload(raw_items):
    if not isinstance(raw_items, list) or len(raw_items) == 0:
        raise OrderError("At least one item must be selected.")
    if len(raw_items) > MAX_ITEMS_PER_ORDER:
        raise OrderError("Too many distinct items in one order.")

    seen_ids = set()
    cleaned = []
    for entry in raw_items:
        if not isinstance(entry, dict):
            raise OrderError("Each order item must be an object with item_id and quantity.")

        item_id_raw = entry.get("item_id")
        qty_raw = entry.get("quantity")

        # item_id must be an integer (or an int-valued string like "3")
        try:
            item_id = int(item_id_raw)
        except (TypeError, ValueError):
            raise OrderError("Menu item id is invalid.")

        # Quantity must be a real integer. Reject bools, floats like 2.5,
        # and numeric strings that aren't whole numbers.
        if isinstance(qty_raw, bool) or not isinstance(qty_raw, (int, float, str)):
            raise OrderError("Quantity must be an integer.")
        try:
            qty_float = float(qty_raw)
        except (TypeError, ValueError):
            raise OrderError("Quantity must be an integer.")
        if qty_float != int(qty_float):
            raise OrderError("Quantity must be an integer.")
        qty = int(qty_float)

        if qty < MIN_QUANTITY or qty > MAX_QUANTITY:
            raise OrderError(f"Quantity must be between {MIN_QUANTITY} and {MAX_QUANTITY}.")

        if item_id in seen_ids:
            raise OrderError("Duplicate menu item in the same order is not allowed.")
        seen_ids.add(item_id)

        cleaned.append({"item_id": item_id, "quantity": qty})

    return cleaned


# ---------------------------------------------------------------------------
# Core checkout logic
# ---------------------------------------------------------------------------

def process_checkout(customer_name_raw, items_raw):
    """
    Validate, price, and persist an order.

    Returns a dict describing the created order. Raises OrderError for
    any business-rule violation. The whole DB portion runs inside a
    single transaction so a failure partway through never leaves stock
    partially reduced (rule #13, #14).
    """
    customer_name = validate_customer_name(customer_name_raw)
    items = validate_items_payload(items_raw)

    with db_transaction() as conn:
        subtotal = 0.0
        priced_items = []  # (menu_item_id, quantity, unit_price, name)

        for entry in items:
            row = conn.execute(
                "SELECT id, name, price, stock, active FROM menu_items WHERE id = ?",
                (entry["item_id"],),
            ).fetchone()

            if row is None:
                raise OrderError(f"Menu item {entry['item_id']} does not exist.")
            if not row["active"]:
                raise OrderError(f"'{row['name']}' is not currently available.")
            if entry["quantity"] > row["stock"]:
                raise OrderError(
                    f"Only {row['stock']} of '{row['name']}' left in stock "
                    f"(requested {entry['quantity']})."
                )

            # Price always comes from the database row, never from the client.
            unit_price = row["price"]
            line_total = unit_price * entry["quantity"]
            subtotal += line_total
            priced_items.append((row["id"], entry["quantity"], unit_price, row["name"]))

        subtotal = round(subtotal, 2)

        if subtotal < MIN_ORDER_VALUE:
            raise OrderError(
                f"Minimum order value is Rs.{MIN_ORDER_VALUE:.2f} "
                f"(current subtotal: Rs.{subtotal:.2f})."
            )

        discount = compute_student_discount(subtotal)
        total = round(subtotal - discount, 2)

        # Everything below writes to the database. Any failure here raises,
        # which triggers a rollback in db_transaction() -- so a crash
        # mid-loop cannot leave stock partially decremented.
        cursor = conn.execute(
            """
            INSERT INTO orders (customer_name, subtotal, discount, total)
            VALUES (?, ?, ?, ?)
            """,
            (customer_name, subtotal, discount, total),
        )
        order_id = cursor.lastrowid

        for menu_item_id, quantity, unit_price, _name in priced_items:
            conn.execute(
                """
                INSERT INTO order_items (order_id, menu_item_id, quantity, unit_price)
                VALUES (?, ?, ?, ?)
                """,
                (order_id, menu_item_id, quantity, unit_price),
            )
            # Stock is reduced only here, after every validation above has
            # already passed for the whole order (rule #13).
            conn.execute(
                "UPDATE menu_items SET stock = stock - ? WHERE id = ?",
                (quantity, menu_item_id),
            )

        return {
            "order_id": order_id,
            "customer_name": customer_name,
            "items": [
                {"name": name, "quantity": qty, "unit_price": price, "line_total": round(price * qty, 2)}
                for (_id, qty, price, name) in priced_items
            ],
            "subtotal": subtotal,
            "discount": discount,
            "total": total,
        }


def compute_student_discount(subtotal):
    """
    10% student discount on orders whose pre-discount subtotal is
    greater than Rs.200. Orders at or below that stay at zero discount.
    """
    if subtotal >= STUDENT_DISCOUNT_THRESHOLD:
        return round(subtotal * STUDENT_DISCOUNT_RATE, 2)
    return 0.0


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    conn = get_connection()
    try:
        items = conn.execute(
            "SELECT id, name, price, stock, active FROM menu_items WHERE active = 1 ORDER BY name"
        ).fetchall()
    finally:
        conn.close()
    return render_template("index.html", menu_items=items)


@app.route("/api/menu", methods=["GET"])
def api_menu():
    conn = get_connection()
    try:
        items = conn.execute(
            "SELECT id, name, price, stock, active FROM menu_items WHERE active = 1 ORDER BY name"
        ).fetchall()
    finally:
        conn.close()
    return jsonify([dict(row) for row in items])


@app.route("/api/checkout", methods=["POST"])
def api_checkout():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Request body must be valid JSON."}), 400

    customer_name_raw = payload.get("customer_name")
    items_raw = payload.get("items")

    try:
        result = process_checkout(customer_name_raw, items_raw)
        return jsonify({"success": True, "order": result}), 201
    except OrderError as e:
        # Deliberately generic: the message is safe, user-facing text.
        # We never leak SQL errors or stack traces to the client.
        return jsonify({"success": False, "error": e.message}), e.status_code
    except sqlite3.Error:
        # Any unexpected database-level failure. Rule #16: don't expose
        # internal details -- log server-side in a real deployment,
        # return a generic message to the user.
        return jsonify({"success": False, "error": "Something went wrong processing your order. Please try again."}), 500


if __name__ == "__main__":
    if not os.path.exists(DB_PATH):
        init_db()
        seed_menu()
    else:
        init_db()  # idempotent, safe to call even if tables already exist
        seed_menu()  # no-op if already seeded
    app.run(debug=True, port=5000)
