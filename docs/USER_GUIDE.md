# USER_GUIDE.md

**Campus Canteen Checkout System — Done by: Billa Shashank**

This guide is for anyone using the checkout screen at the counter — no
technical background needed.

## Opening the application

Ask whoever set up the computer to start the application (they'll run one
command). Once it's running, open a web browser and go to:

```
http://127.0.0.1:5000
```

You'll see the canteen menu with today's items, prices, and how many are
left in stock.

## Selecting food

Each row in the menu table is one item — its name, price, and how many
are currently in stock. Next to each item is a small box where you type
how many you want (this is the "Quantity" box). Leave it at 0 for
anything you don't want.

## Entering quantity

Type a whole number from 1 to 10 in the quantity box for each item you
want. You can select more than one item at a time — just fill in a
quantity for each one you're ordering. You can't order more than 10 of a
single item in one order, and you can't order more of an item than is
currently in stock.

## Placing an order

1. Type your name in the "Name" box.
2. Fill in the quantity for each item you want.
3. Press the green **Place Order** button.

If everything checks out, you'll immediately see your Order ID and a
breakdown of what you ordered.

## How the total is calculated

The screen shows three numbers after you order:

* **Subtotal** — the price of everything you ordered, added up.
* **Student Discount** — see below.
* **Total** — what you actually owe: subtotal minus the discount.

All of this is calculated by the system itself using the real menu
prices — it isn't something typed in by whoever's using the screen, so
it can't accidentally (or deliberately) be entered wrong.

There is also a minimum order: your subtotal has to be at least ₹50
before you can check out. If it's less, you'll see a message asking you
to add more items.

## How the student discount works

If your order's subtotal (before any discount) is **₹200 or more**, you
automatically get **10% off**. There's nothing to enter or select for
this — if your order qualifies, the discount shows up on its own. Orders
under ₹200 don't get a discount, and that's fine — it just means the
order stays as-is.

Example: order Rs.220 worth of food → discount is Rs.22 → you pay Rs.198.

## What common error messages mean

* **"Customer name is required."** — the Name box was left empty. Type a
  name and try again.
* **"Customer name must be 60 characters or fewer."** — the name typed in
  is unusually long; shorten it.
* **"At least one item must be selected."** — every quantity box was left
  at 0. Set a quantity of 1 or more for at least one item.
* **"Quantity must be between 1 and 10."** — someone typed 0, a negative
  number, or something over 10 into a quantity box. Fix that item's
  quantity.
* **"Duplicate menu item in the same order is not allowed."** — this
  shouldn't normally happen through the screen itself, but if it does,
  it means the same item was somehow submitted twice in one order.
* **"[Item name] is not currently available."** — that item has been
  taken off today's menu by the canteen staff (marked inactive). It won't
  normally show on the screen at all, but the system double-checks this
  on every order just in case.
* **"Only N of '[item name]' left in stock (requested M)."** — you asked
  for more of an item than is currently available. Lower the quantity to
  N or less.
* **"Minimum order value is Rs.50.00 (current subtotal: Rs.X)."** — your
  order isn't big enough yet. Add more items until the subtotal reaches
  at least ₹50.
* **"Could not reach the server. Please try again."** — this is a
  connection problem, not something wrong with your order. Try pressing
  Place Order again, and let whoever manages the computer know if it
  keeps happening.
