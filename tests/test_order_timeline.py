"""The order tracker stays in step with the order status."""

from app.models.order import Order


def test_listing_repairs_every_stale_timeline(
    client, db, auth, make_user, make_product, place_order
):
    user = make_user()
    product = make_product(stock=50)
    for _ in range(3):
        place_order(user, product)

    # A status change made outside the API leaves the stored timeline behind.
    for order in db.query(Order).all():
        order.status = "shipped"
    db.commit()

    orders = client.get("/api/orders", headers=auth(user)).json()["items"]
    assert len(orders) == 3
    for order in orders:
        stages = [entry["status"] for entry in order["timeline"]]
        assert stages == ["pending", "confirmed", "packed", "shipped"]
