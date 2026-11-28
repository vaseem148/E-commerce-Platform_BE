"""Slug generation."""

import pytest

from app.models.product import Product
from app.services.slugs import MAX_SLUG_LENGTH, slugify, unique_slug


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Aurora Pro / Wireless_Headphones", "aurora-pro-wireless-headphones"),
        ("  --Café Crème!  ", "cafe-creme"),
        ("!!!", "item"),
        ("", "item"),
    ],
)
def test_slugify(value, expected):
    assert slugify(value) == expected


def test_long_names_never_end_in_a_hyphen():
    slug = slugify("a" * (MAX_SLUG_LENGTH - 1) + " tail")
    assert slug == "a" * (MAX_SLUG_LENGTH - 1)


def test_collisions_get_a_numeric_suffix(db, make_product):
    first = make_product(slug="lamp")
    make_product(slug="lamp-2")

    assert unique_slug(db, Product, "Lamp") == "lamp-3"
    assert unique_slug(db, Product, "Lamp", exclude_id=first.id) == "lamp"
