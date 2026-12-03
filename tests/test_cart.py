"""Cart lines, stock limits and ownership."""

import pytest


@pytest.fixture
def headers(auth, make_user):
    return auth(make_user())


def add(client, headers, product, quantity=1):
    body = {"product_id": product.id, "quantity": quantity}
    return client.post("/api/cart/items", json=body, headers=headers)


def test_adding_twice_merges_into_one_line(client, headers, make_product):
    product = make_product(price=250.0)
    add(client, headers, product, 2)
    cart = add(client, headers, product, 1).json()

    assert len(cart["items"]) == 1
    assert cart["count"] == 3
    assert cart["subtotal"] == 750.0
    assert cart["total"] == 836.5  # 750 + 49 shipping + 37.50 tax


def test_stock_is_checked_against_the_resulting_quantity(client, headers, make_product):
    product = make_product(stock=3)
    assert add(client, headers, product, 2).status_code == 201

    response = add(client, headers, product, 2)
    assert response.status_code == 400
    assert response.json()["detail"] == "Only 3 left in stock"


def test_sold_out_and_unpublished_products_cannot_be_added(client, headers, make_product):
    assert add(client, headers, make_product(stock=0)).status_code == 400
    assert add(client, headers, make_product(is_active=False)).status_code == 404


def test_quantity_zero_removes_the_line(client, headers, make_product):
    item = add(client, headers, make_product()).json()["items"][0]
    url = f"/api/cart/items/{item['id']}"
    cart = client.patch(url, json={"quantity": 0}, headers=headers).json()
    assert cart["items"] == []
    assert cart["total"] == 0


def test_cart_lines_belong_to_their_owner(client, headers, auth, make_user, make_product):
    item = add(client, headers, make_product()).json()["items"][0]
    stranger = auth(make_user())
    url = f"/api/cart/items/{item['id']}"
    assert client.patch(url, json={"quantity": 5}, headers=stranger).status_code == 404
    assert client.delete(url, headers=stranger).status_code == 404
