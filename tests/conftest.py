"""
conftest.py

Shared pytest fixtures. `client` gives every test a fresh Flask test
client backed by a freshly reset database (fresh schema + fresh seed
data), so tests never leak state into each other and stock levels are
predictable.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from models import reset_db_for_tests
import app as app_module


@pytest.fixture
def client():
    reset_db_for_tests()
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as c:
        yield c


@pytest.fixture
def menu_ids(client):
    """Convenience fixture: dict of menu item name -> id, from a live DB read."""
    resp = client.get("/api/menu")
    data = resp.get_json()
    return {item["name"]: item["id"] for item in data}


@pytest.fixture
def live_server():
    """
    Starts the real Flask app on a background thread with a real
    listening socket, for Playwright end-to-end tests that need an
    actual HTTP server (not the Flask test client). Yields the base
    URL, then shuts the server down.
    """
    import threading
    from werkzeug.serving import make_server

    reset_db_for_tests()
    app_module.app.config["TESTING"] = True

    server = make_server("127.0.0.1", 5055, app_module.app)
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()

    yield "http://127.0.0.1:5055"

    server.shutdown()
    thread.join(timeout=5)
