// Campus Canteen Checkout System
// Done by: Billa Shashank
//
// This file only collects what the user selected and displays whatever
// the server returns. It never computes price, discount, or total --
// that all happens in app.py. If you change these numbers here, it
// changes nothing about what actually gets charged, because the server
// recalculates everything from its own database on every request.

const checkoutBtn = document.getElementById("checkout-btn");
const resultDiv = document.getElementById("result");

function collectSelectedItems() {
  const rows = document.querySelectorAll(".qty-input");
  const items = [];
  rows.forEach((input) => {
    const qty = parseInt(input.value, 10);
    if (!Number.isNaN(qty) && qty > 0) {
      items.push({
        item_id: parseInt(input.dataset.itemId, 10),
        quantity: qty,
      });
    }
  });
  return items;
}

function renderError(message) {
  resultDiv.innerHTML = `<div class="error-box" id="error-message">${escapeHtml(message)}</div>`;
}

function renderSuccess(order) {
  const rows = order.items
    .map(
      (i) =>
        `<tr><td>${escapeHtml(i.name)} x ${i.quantity}</td><td>Rs.${i.line_total.toFixed(2)}</td></tr>`
    )
    .join("");

  resultDiv.innerHTML = `
    <div class="success-box" id="order-success">
      <strong>Order placed! Order ID: <span id="order-id">${order.order_id}</span></strong>
      <table>
        ${rows}
        <tr><td>Subtotal</td><td id="subtotal">Rs.${order.subtotal.toFixed(2)}</td></tr>
        <tr><td>Student Discount</td><td id="discount">Rs.${order.discount.toFixed(2)}</td></tr>
        <tr class="totals-row"><td>Total</td><td id="total">Rs.${order.total.toFixed(2)}</td></tr>
      </table>
    </div>
  `;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

async function handleCheckout() {
  const customerName = document.getElementById("customer-name").value;
  const items = collectSelectedItems();

  checkoutBtn.disabled = true;
  resultDiv.innerHTML = "";

  try {
    const response = await fetch("/api/checkout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ customer_name: customerName, items: items }),
    });
    const data = await response.json();

    if (response.ok && data.success) {
      renderSuccess(data.order);
    } else {
      renderError(data.error || "Order could not be placed.");
    }
  } catch (err) {
    renderError("Could not reach the server. Please try again.");
  } finally {
    checkoutBtn.disabled = false;
  }
}

checkoutBtn.addEventListener("click", handleCheckout);
