"""
tests/test_e2e.py

Real browser tests using Playwright, run against a real Flask server
(via the `live_server` fixture in conftest.py) rather than the Flask
test client. These exercise the actual HTML page and JavaScript, not
just the API.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright


def test_place_valid_order_through_ui(live_server):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_server + "/")

        page.fill("#customer-name", "Shashank")
        # Masala Dosa is the second seeded item alphabetically among 7 active
        # items; select it robustly by row content instead of assuming order.
        row = page.locator("tr", has_text="Masala Dosa")
        row.locator(".qty-input").fill("2")

        page.click("#checkout-btn")
        page.wait_for_selector("#order-success", timeout=5000)

        subtotal_text = page.locator("#subtotal").inner_text()
        assert "120.00" in subtotal_text
        total_text = page.locator("#total").inner_text()
        assert "120.00" in total_text

        browser.close()


def test_invalid_order_shows_error_in_ui(live_server):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_server + "/")

        # No name entered, no items selected -> click Place Order directly.
        page.click("#checkout-btn")
        page.wait_for_selector("#error-message", timeout=5000)

        error_text = page.locator("#error-message").inner_text()
        assert "name" in error_text.lower()

        browser.close()


def test_below_minimum_order_shows_error_in_ui(live_server):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_server + "/")

        page.fill("#customer-name", "Test User")
        row = page.locator("tr", has_text="Samosa")  # Rs.15, well below Rs.50 minimum
        row.locator(".qty-input").fill("1")

        page.click("#checkout-btn")
        page.wait_for_selector("#error-message", timeout=5000)

        error_text = page.locator("#error-message").inner_text()
        assert "minimum" in error_text.lower()

        browser.close()


def test_menu_renders_all_active_items(live_server):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_server + "/")

        rows = page.locator("#menu-table tbody tr")
        # 7 active items were seeded (the 8th, Discontinued Cutlet, is inactive
        # and must NOT appear in the UI).
        assert rows.count() == 7
        assert page.locator("text=Discontinued Cutlet").count() == 0

        browser.close()
