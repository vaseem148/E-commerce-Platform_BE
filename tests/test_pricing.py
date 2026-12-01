"""The pricing rules: discount, shipping, tax and total."""

import pytest

from app.models.coupon import Coupon
from app.services.pricing import compute_discount, compute_totals, format_inr


def coupon(**values) -> Coupon:
    return Coupon(**{"code": "TEST", "type": "percent", "value": 10.0, "min_order": 0.0, **values})


@pytest.mark.parametrize(
    ("subtotal", "values", "expected"),
    [
        (1000.0, {}, 100.0),
        (1000.0, {"value": 50.0, "max_discount": 200.0}, 200.0),
        (1000.0, {"type": "flat", "value": 150.0}, 150.0),
        (100.0, {"type": "flat", "value": 150.0}, 100.0),
        (499.0, {"min_order": 500.0}, 0.0),
        (0.0, {}, 0.0),
    ],
)
def test_discount(subtotal, values, expected):
    assert compute_discount(subtotal, coupon(**values)) == expected


def test_no_coupon_means_no_discount():
    assert compute_discount(1000.0, None) == 0.0


def test_shipping_is_free_from_the_threshold():
    assert compute_totals(998.99)["shipping"] == 49.0
    assert compute_totals(999.0)["shipping"] == 0.0


def test_the_discount_counts_against_free_shipping():
    totals = compute_totals(1000.0, 100.0)
    assert totals == {
        "subtotal": 1000.0,
        "discount": 100.0,
        "shipping": 49.0,
        "tax": 45.0,
        "total": 994.0,
    }


def test_a_fully_discounted_cart_costs_nothing():
    assert compute_totals(200.0, 500.0)["total"] == 0.0


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        (0, "0"),
        (999, "999"),
        (1234567, "12,34,567"),
        (1299.5, "1,299.50"),
        (-45000, "-45,000"),
    ],
)
def test_format_inr(amount, expected):
    assert format_inr(amount) == expected
