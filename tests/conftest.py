"""Shared fixtures: an isolated SQLite file, an API client and row factories."""

from __future__ import annotations

import os
import tempfile
from itertools import count
from pathlib import Path

# Settings are read once at import time, so the environment has to be in place
# before anything from ``app`` is imported. The real nexa.db is never touched.
_TMP_DIR = tempfile.TemporaryDirectory(prefix="nexa-tests-", ignore_cleanup_errors=True)
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(_TMP_DIR.name) / 'test.db').as_posix()}"
os.environ["AUTO_SEED"] = "false"
os.environ["PBKDF2_ITERATIONS"] = "1000"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.security import create_access_token, hash_password  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.address import Address  # noqa: E402
from app.models.category import Category  # noqa: E402
from app.models.coupon import Coupon  # noqa: E402
from app.models.product import Product  # noqa: E402
from app.models.user import User  # noqa: E402

PASSWORD = "Secret@123"
_sequence = count(1)


@pytest.fixture(autouse=True)
def _fresh_schema():
    """Every test starts from empty tables."""
    init_db()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db(_fresh_schema):
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(_fresh_schema):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def make_user(db):
    def _make(**overrides) -> User:
        n = next(_sequence)
        values = {
            "name": f"Shopper {n}",
            "email": f"shopper{n}@example.com",
            "password_hash": hash_password(PASSWORD),
            "role": "user",
            **overrides,
        }
        user = User(**values)
        db.add(user)
        db.commit()
        return user

    return _make


@pytest.fixture
def auth():
    """Authorization headers for a user."""

    def _headers(user: User) -> dict:
        return {"Authorization": f"Bearer {create_access_token(user.id)}"}

    return _headers


@pytest.fixture
def category(db) -> Category:
    row = Category(name="Audio", slug="audio", description="", image_url="")
    db.add(row)
    db.commit()
    return row


@pytest.fixture
def make_product(db, category):
    def _make(**overrides) -> Product:
        n = next(_sequence)
        values = {
            "name": f"Product {n}",
            "slug": f"product-{n}",
            "price": 500.0,
            "stock": 10,
            "brand": "Aurora",
            "category_id": category.id,
            **overrides,
        }
        product = Product(**values)
        db.add(product)
        db.commit()
        return product

    return _make


@pytest.fixture
def make_coupon(db):
    def _make(**overrides) -> Coupon:
        values = {"code": f"SAVE{next(_sequence)}", "type": "percent", "value": 10.0, **overrides}
        coupon = Coupon(**values)
        db.add(coupon)
        db.commit()
        return coupon

    return _make


@pytest.fixture
def place_order(client, db, auth):
    """Check out ``quantity`` units of a product through the real API."""

    def _place(user: User, product: Product, *, quantity=1, payment_method="cod", coupon=None):
        headers = auth(user)
        address = Address(
            user_id=user.id,
            full_name=user.name,
            phone="9876543210",
            line1="12 Anna Salai",
            city="Chennai",
            state="Tamil Nadu",
            pincode="600002",
        )
        db.add(address)
        db.commit()

        response = client.post(
            "/api/cart/items",
            json={"product_id": product.id, "quantity": quantity},
            headers=headers,
        )
        assert response.status_code == 201, response.text
        if coupon is not None:
            response = client.post(
                "/api/cart/coupon", json={"code": coupon.code}, headers=headers
            )
            assert response.status_code == 200, response.text

        response = client.post(
            "/api/orders",
            json={"address_id": address.id, "payment_method": payment_method},
            headers=headers,
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _place
