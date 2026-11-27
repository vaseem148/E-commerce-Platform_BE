"""Order management from the back office."""

import pytest

from app.models.coupon import Coupon
from app.models.product import Product


@pytest.fixture
def admin(auth, make_user):
    return auth(make_user(role="admin"))


def test_cancel_and_reopen_keep_the_counters_right(
    client, db, admin, make_user, make_product, make_coupon, place_order
):
    product, coupon = make_product(stock=10), make_coupon()
    order = place_order(make_user(), product, quantity=3, payment_method="upi", coupon=coupon)
    url = f"/api/admin/orders/{order['order_number']}"

    def counters():
        db.expire_all()
        row = db.get(Product, product.id)
        return row.stock, row.sold_count, db.get(Coupon, coupon.id).used_count

    assert counters() == (7, 3, 1)

    cancelled = client.patch(url, json={"status": "cancelled"}, headers=admin).json()
    assert cancelled["payment_status"] == "refunded"
    assert counters() == (10, 0, 0)

    client.patch(url, json={"status": "confirmed"}, headers=admin)
    assert counters() == (7, 3, 1)


def test_delivering_a_cod_order_settles_the_payment(
    client, admin, make_user, make_product, place_order
):
    order = place_order(make_user(), make_product())
    assert order["payment_status"] == "pending"

    url = f"/api/admin/orders/{order['order_number']}"
    delivered = client.patch(url, json={"status": "delivered"}, headers=admin).json()
    assert delivered["payment_status"] == "paid"


def test_unknown_status_is_rejected(client, admin, make_user, make_product, place_order):
    order = place_order(make_user(), make_product())
    url = f"/api/admin/orders/{order['order_number']}"
    assert client.patch(url, json={"status": "teleported"}, headers=admin).status_code == 400
    assert client.patch(url, json={}, headers=admin).status_code == 400
