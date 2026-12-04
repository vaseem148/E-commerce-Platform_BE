"""Checkout, order history and customer cancellation."""

from app.models.coupon import Coupon
from app.models.product import Product


def test_checkout_snapshots_prices_and_empties_the_cart(
    client, db, auth, make_user, make_product, make_coupon, place_order
):
    user, product, coupon = make_user(), make_product(price=600.0), make_coupon()
    order = place_order(user, product, quantity=2, payment_method="card", coupon=coupon)

    assert order["status"] == "confirmed"
    assert order["payment_status"] == "paid"
    assert order["subtotal"] == 1200.0
    assert order["discount"] == 120.0
    assert order["total"] == 1134.0  # 1080 + free shipping + 54 tax
    assert client.get("/api/cart", headers=auth(user)).json()["items"] == []

    # A later price change must not rewrite history.
    db.get(Product, product.id).price = 999.0
    db.commit()
    url = f"/api/orders/{order['order_number']}"
    assert client.get(url, headers=auth(user)).json()["items"][0]["price"] == 600.0


def test_checkout_needs_an_address_and_a_cart(client, auth, make_user, make_product, place_order):
    user = make_user()
    missing = client.post("/api/orders", json={"address_id": 999}, headers=auth(user))
    assert missing.status_code == 404

    place_order(user, make_product())
    address = client.get("/api/addresses", headers=auth(user)).json()[0]
    empty = client.post("/api/orders", json={"address_id": address["id"]}, headers=auth(user))
    assert empty.status_code == 400
    assert empty.json()["detail"] == "Your cart is empty"


def test_cancelling_restocks_and_refunds(
    client, db, auth, make_user, make_product, make_coupon, place_order
):
    user, product, coupon = make_user(), make_product(stock=5), make_coupon()
    order = place_order(user, product, quantity=2, payment_method="upi", coupon=coupon)
    url = f"/api/orders/{order['order_number']}/cancel"

    cancelled = client.post(url, headers=auth(user)).json()
    assert cancelled["status"] == "cancelled"
    assert cancelled["payment_status"] == "refunded"
    assert cancelled["timeline"][-1]["status"] == "cancelled"

    db.expire_all()
    assert db.get(Product, product.id).stock == 5
    assert db.get(Coupon, coupon.id).used_count == 0
    assert client.post(url, headers=auth(user)).status_code == 400


def test_orders_are_private_to_their_owner(client, auth, make_user, make_product, place_order):
    order = place_order(make_user(), make_product())
    stranger = auth(make_user())
    assert client.get(f"/api/orders/{order['order_number']}", headers=stranger).status_code == 404
    assert client.get("/api/orders", headers=stranger).json()["total"] == 0


def test_history_filters_by_status(client, auth, make_user, make_product, place_order):
    user = make_user()
    place_order(user, make_product())
    headers = auth(user)
    assert client.get("/api/orders?status=pending", headers=headers).json()["total"] == 1
    assert client.get("/api/orders?status=shipped", headers=headers).json()["total"] == 0
    assert client.get("/api/orders?status=nonsense", headers=headers).status_code == 400
