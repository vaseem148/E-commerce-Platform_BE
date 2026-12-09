"""Settings parsing and safety checks."""

import pytest

from app.core.config import DEFAULT_SECRET_KEY, Settings


@pytest.mark.parametrize(
    ("debug", "key", "insecure"),
    [
        (True, DEFAULT_SECRET_KEY, False),
        (False, DEFAULT_SECRET_KEY, True),
        (False, "a-private-key-from-the-environment", False),
    ],
)
def test_demo_secret_is_flagged_outside_debug(debug, key, insecure):
    assert Settings(DEBUG=debug, SECRET_KEY=key).has_insecure_secret is insecure


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", []),
        ("*", ["*"]),
        (" https://a.example , https://b.example,", ["https://a.example", "https://b.example"]),
    ],
)
def test_cors_origins_are_split_and_trimmed(raw, expected):
    assert Settings(CORS_ORIGINS=raw).cors_origins_list == expected
