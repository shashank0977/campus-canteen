"""
models.py

Thin data-access layer around a single SQLite file.

I kept this deliberately simple: no ORM. For a project this size, raw
parameterized SQL is easier to reason about and easier to defend in an
interview than explaining SQLAlchemy's session/unit-of-work behavior on
top of it. Every query here uses "?" placeholders, so user input is never
concatenated into SQL text.
"""

import sqlite3
from contextlib import contextmanager

DB_PATH = "canteen.db"


def get_connection():
    """Return a new SQLite connection with row access by column name."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # Enforce foreign key constraints (SQLite disables this by default).
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_transaction():
    """
    Context manager that yields a connection and commits on success,
    rolling back on any exception. This is what guarantees business
    rule #14: order creation and stock reduction happen transactionally.
    """
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create tables if they do not already exist."""
    with db_transaction() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS menu_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                price REAL NOT NULL CHECK (price > 0),
                stock INTEGER NOT NULL CHECK (stock >= 0),
                active INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                subtotal REAL NOT NULL,
                discount REAL NOT NULL DEFAULT 0,
                total REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                menu_item_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity > 0),
                unit_price REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (menu_item_id) REFERENCES menu_items(id)
            )
            """
        )


def seed_menu(reset=False):
    """
    Insert a small, realistic canteen menu.

    reset=True wipes existing menu rows first. This is used by tests so
    every test run starts from a known stock level, and by the CLI seed
    command for local development.
    """
    with db_transaction() as conn:
        if reset:
            conn.execute("DELETE FROM order_items")
            conn.execute("DELETE FROM orders")
            conn.execute("DELETE FROM menu_items")

        existing = conn.execute("SELECT COUNT(*) AS c FROM menu_items").fetchone()["c"]
        if existing > 0 and not reset:
            return  # already seeded, don't duplicate rows

        items = [
            ("Veg Sandwich", 40.0, 20, 1),
            ("Masala Dosa", 60.0, 15, 1),
            ("Cold Coffee", 45.0, 25, 1),
            ("Samosa", 15.0, 30, 1),
            ("Veg Biryani", 90.0, 10, 1),
            ("Bottled Water", 20.0, 50, 1),
            ("Paneer Roll", 70.0, 12, 1),
            ("Discontinued Cutlet", 35.0, 5, 0),  # inactive item, for testing rule #8
        ]
        conn.executemany(
            "INSERT INTO menu_items (name, price, stock, active) VALUES (?, ?, ?, ?)",
            items,
        )


def reset_db_for_tests():
    """Full reset used by the test suite: fresh schema + fresh seed data."""
    import os

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()
    seed_menu(reset=True)
