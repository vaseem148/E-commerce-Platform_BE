"""Product reviews and the rating aggregates they maintain."""

REVIEW = {"rating": 4, "title": "Solid", "comment": "Does the job."}


def test_review_updates_the_product_rating(client, auth, make_user, make_product):
    product = make_product()
    url = f"/api/products/{product.slug}/reviews"

    assert client.post(url, json=REVIEW, headers=auth(make_user())).status_code == 201
    second = client.post(url, json={**REVIEW, "rating": 1}, headers=auth(make_user()))
    assert second.status_code == 201

    detail = client.get(f"/api/products/{product.slug}").json()
    assert detail["rating"] == 2.5
    assert detail["review_count"] == 2


def test_one_review_per_customer(client, auth, make_user, make_product):
    headers = auth(make_user())
    url = f"/api/products/{make_product().slug}/reviews"
    assert client.post(url, json=REVIEW, headers=headers).status_code == 201
    assert client.post(url, json=REVIEW, headers=headers).status_code == 400


def test_only_the_author_or_an_admin_can_delete(client, auth, make_user, make_product):
    author, stranger, admin = make_user(), make_user(), make_user(role="admin")
    url = f"/api/products/{make_product().slug}/reviews"
    review_id = client.post(url, json=REVIEW, headers=auth(author)).json()["id"]

    assert client.delete(f"/api/reviews/{review_id}", headers=auth(stranger)).status_code == 403
    assert client.delete(f"/api/reviews/{review_id}", headers=auth(admin)).status_code == 204


def test_unpublished_products_hide_their_reviews(client, auth, make_user, make_product):
    url = f"/api/products/{make_product(is_active=False).slug}/reviews"
    shopper, admin = auth(make_user()), auth(make_user(role="admin"))

    assert client.get(url).status_code == 404
    assert client.post(url, json=REVIEW, headers=shopper).status_code == 404
    assert client.get(url, headers=admin).status_code == 200
