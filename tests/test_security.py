"""Password hashing, access tokens and the auth guards built on them."""

from datetime import timedelta

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_token,
    dummy_password_hash,
    hash_password,
    needs_rehash,
    verify_password,
)


def test_password_round_trip_uses_a_fresh_salt():
    first, second = hash_password("Secret@123"), hash_password("Secret@123")
    assert first != second
    assert verify_password("Secret@123", first)
    assert not verify_password("secret@123", first)


@pytest.mark.parametrize("stored", [None, "", "garbage", "md5$1$00$00", "pbkdf2_sha256$x$zz$zz"])
def test_malformed_hashes_never_verify(stored):
    assert verify_password("anything", stored) is False


def test_the_dummy_hash_matches_nothing():
    assert not verify_password("", dummy_password_hash())
    assert not verify_password("password", dummy_password_hash())
    assert not needs_rehash(dummy_password_hash())


def test_weaker_hashes_are_flagged_for_an_upgrade():
    weak = hash_password("Secret@123", iterations=settings.PBKDF2_ITERATIONS - 1)
    assert needs_rehash(weak)
    assert not needs_rehash(hash_password("Secret@123"))


def test_token_round_trip():
    claims = decode_token(create_access_token(42, extra_claims={"role": "admin"}))
    assert claims["sub"] == "42"
    assert claims["role"] == "admin"


def test_expired_and_forged_tokens_are_refused():
    expired = create_access_token(1, expires_delta=timedelta(seconds=-1))
    forged = jwt.encode({"sub": "1"}, "x" * 32, algorithm="HS256")
    assert decode_token(expired) is None
    assert decode_token(forged) is None
    assert decode_token("") is None


def test_protected_routes_check_the_token(client, auth, make_user):
    assert client.get("/api/auth/me").status_code == 401
    bad = {"Authorization": "Bearer not-a-token"}
    assert client.get("/api/auth/me", headers=bad).status_code == 401

    inactive = make_user(is_active=False)
    assert client.get("/api/auth/me", headers=auth(inactive)).status_code == 403
