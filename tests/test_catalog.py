"""Product search, filters, facets, sorting and pagination."""


def names(response):
    assert response.status_code == 200, response.text
    return [item["name"] for item in response.json()["items"]]


def test_every_search_word_has_to_match(client, make_product):
    make_product(name="Wireless Headphones")
    make_product(name="Wired Headphones")
    make_product(name="Wireless Mouse")
    assert names(client.get("/api/products?search=wireless headphones")) == ["Wireless Headphones"]


def test_search_treats_wildcards_as_text(client, make_product):
    make_product(name="Cotton 50% Blend")
    make_product(name="Plain Shirt")
    found = client.get("/api/products", params={"search": "50%"})
    assert names(found) == ["Cotton 50% Blend"]


def test_tag_filter_matches_whole_tags(client, make_product):
    make_product(name="Laptop", tags=["pro"])
    make_product(name="Beamer", tags=["projector"])
    assert names(client.get("/api/products?tag=pro")) == ["Laptop"]


def test_brand_facet_ignores_the_brand_filter(client, make_product):
    make_product(brand="Aurora")
    make_product(brand="Aurora")
    make_product(brand="Volt")

    body = client.get("/api/products?brand=volt").json()
    assert body["total"] == 1
    assert body["facets"]["brands"] == [
        {"name": "Aurora", "count": 2},
        {"name": "Volt", "count": 1},
    ]


def test_price_filter_accepts_a_reversed_range(client, make_product):
    make_product(name="Cheap", price=100.0)
    make_product(name="Middle", price=500.0)
    make_product(name="Dear", price=900.0)
    assert names(client.get("/api/products?min_price=600&max_price=200")) == ["Middle"]


def test_sorting_and_pagination(client, make_product):
    for price in (300.0, 100.0, 200.0):
        make_product(name=f"P{price:.0f}", price=price)

    first = client.get("/api/products?sort=price_asc&page_size=2")
    assert names(first) == ["P100", "P200"]
    assert first.json()["pages"] == 2
    assert names(client.get("/api/products?sort=price_asc&page_size=2&page=2")) == ["P300"]


def test_unpublished_products_are_only_visible_to_admins(client, auth, make_user, make_product):
    product = make_product(is_active=False)
    url = f"/api/products/{product.slug}"
    assert names(client.get("/api/products")) == []
    assert client.get(url).status_code == 404
    assert client.get(url, headers=auth(make_user(role="admin"))).status_code == 200
