"""The address book and its single-default rule."""

import pytest

from app.api.v1.addresses import MAX_ADDRESSES

ADDRESS = {
    "full_name": "Priya Sharma",
    "phone": "9876543210",
    "line1": "12 Anna Salai",
    "city": "Chennai",
    "state": "Tamil Nadu",
    "pincode": "600002",
}


@pytest.fixture
def headers(auth, make_user):
    return auth(make_user())


def defaults(client, headers):
    rows = client.get("/api/addresses", headers=headers).json()
    return [row["id"] for row in rows if row["is_default"]]


def test_there_is_always_exactly_one_default(client, headers):
    first = client.post("/api/addresses", json=ADDRESS, headers=headers).json()
    assert defaults(client, headers) == [first["id"]]

    body = {**ADDRESS, "is_default": True}
    second = client.post("/api/addresses", json=body, headers=headers).json()
    assert defaults(client, headers) == [second["id"]]

    client.delete(f"/api/addresses/{second['id']}", headers=headers)
    assert defaults(client, headers) == [first["id"]]


def test_blank_fields_are_rejected_on_update(client, headers):
    row = client.post("/api/addresses", json=ADDRESS, headers=headers).json()
    url = f"/api/addresses/{row['id']}"
    response = client.patch(url, json={"city": "   "}, headers=headers)
    assert response.status_code == 400
    assert response.json()["detail"] == "City cannot be empty"


def test_the_address_book_has_a_limit(client, headers):
    for _ in range(MAX_ADDRESSES):
        assert client.post("/api/addresses", json=ADDRESS, headers=headers).status_code == 201
    assert client.post("/api/addresses", json=ADDRESS, headers=headers).status_code == 400


def test_other_customers_addresses_are_not_found(client, headers, auth, make_user):
    row = client.post("/api/addresses", json=ADDRESS, headers=headers).json()
    stranger = auth(make_user())
    url = f"/api/addresses/{row['id']}"
    assert client.patch(url, json={"city": "Madurai"}, headers=stranger).status_code == 404
    assert client.delete(url, headers=stranger).status_code == 404
