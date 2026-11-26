"""Coupon management and redemption rules."""

from datetime import timedelta

import pytest

from app.db.base import utcnow
from app.models.coupon import Coupon


@pytest.fixture
def admin(auth, make_user):
    return auth(make_user(role="admin"))


def test_expiry_is_stored_in_utc(client, admin):
    body = {"code": "diwali", "value": 10, "expires_at": "2030-11-01T05:30:00+05:30"}
    created = client.post("/api/admin/coupons", json=body, headers=admin)
    assert created.status_code == 201
    assert created.json()["code"] == "DIWALI"
    assert created.json()["expires_at"] == "2030-11-01T00:00:00"

    url = f"/api/admin/coupons/{created.json()['id']}"
    updated = client.patch(url, json={"expires_at": "2030-11-02T00:00:00Z"}, headers=admin)
    assert updated.json()["expires_at"] == "2030-11-02T00:00:00"

    cleared = client.patch(url, json={"expires_at": None}, headers=admin)
    assert cleared.json()["expires_at"] is None


def test_percentage_cannot_exceed_100(client, admin):
    body = {"code": "TOOMUCH", "type": "percent", "value": 120}
    assert client.post("/api/admin/coupons", json=body, headers=admin).status_code == 400


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"expires_at": utcnow() - timedelta(days=1)}, "expired"),
        ({"is_active": False}, "no longer active"),
        ({"min_order": 5000.0}, "minimum order of Rs. 5,000"),
    ],
)
def test_unusable_coupons_explain_why(
    client, auth, make_user, make_product, make_coupon, overrides, message
):
    headers = auth(make_user())
    coupon = make_coupon(**overrides)
    client.post("/api/cart/items", json={"product_id": make_product().id}, headers=headers)

    response = client.post("/api/cart/coupon", json={"code": coupon.code}, headers=headers)
    assert response.status_code == 400
    assert message in response.json()["detail"]


def test_expired_coupon_is_detached_from_the_cart(
    client, db, auth, make_user, make_product, make_coupon
):
    headers = auth(make_user())
    coupon = make_coupon()
    client.post("/api/cart/items", json={"product_id": make_product().id}, headers=headers)
    applied = client.post("/api/cart/coupon", json={"code": coupon.code}, headers=headers)
    assert applied.json()["discount"] == 50.0

    db.get(Coupon, coupon.id).expires_at = utcnow() - timedelta(minutes=1)
    db.commit()

    cart = client.get("/api/cart", headers=headers).json()
    assert cart["discount"] == 0
    assert cart["coupon"] is None
