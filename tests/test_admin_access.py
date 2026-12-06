"""Every admin route refuses anonymous callers and ordinary customers."""

import pytest

from app.main import app

ADMIN_PATHS = {
    path: operations
    for path, operations in app.openapi()["paths"].items()
    if path.startswith("/api/admin")
}
ADMIN_ROUTES = [
    (method.upper(), path) for path, operations in ADMIN_PATHS.items() for method in operations
]


def test_admin_routes_were_found():
    assert len(ADMIN_ROUTES) >= 15


@pytest.mark.parametrize(("method", "path"), ADMIN_ROUTES)
def test_admin_routes_are_guarded(client, auth, make_user, method, path):
    url = path
    for name in ("product_id", "user_id", "coupon_id", "category_id", "order_number"):
        url = url.replace("{" + name + "}", "1")
    assert "{" not in url

    assert client.request(method, url).status_code == 401
    assert client.request(method, url, headers=auth(make_user())).status_code == 403


def test_dashboard_counts_exclude_cancelled_orders(
    client, auth, make_user, make_product, place_order
):
    admin = auth(make_user(role="admin"))
    kept = place_order(make_user(), make_product())
    dropped = place_order(make_user(), make_product())
    url = f"/api/admin/orders/{dropped['order_number']}"
    client.patch(url, json={"status": "cancelled"}, headers=admin)

    stats = client.get("/api/admin/stats?days=7", headers=admin).json()
    assert stats["orders"] == 1
    assert stats["revenue"] == kept["total"]
    assert len(stats["revenue_series"]) == 7
