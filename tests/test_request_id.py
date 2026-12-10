"""Request ids on responses and in error logs."""

import re

from fastapi.testclient import TestClient

from app.core.deps import get_db
from app.main import app


def test_each_response_gets_its_own_id(client):
    first = client.get("/api/health").headers["X-Request-ID"]
    second = client.get("/api/health").headers["X-Request-ID"]
    assert re.fullmatch(r"[0-9a-f]{32}", first)
    assert first != second


def test_a_safe_incoming_id_is_kept(client):
    response = client.get("/api/health", headers={"X-Request-ID": "proxy-42"})
    assert response.headers["X-Request-ID"] == "proxy-42"


def test_an_unsafe_incoming_id_is_replaced(client):
    for bad in ("has spaces", "x" * 65, "a;b"):
        response = client.get("/api/health", headers={"X-Request-ID": bad})
        assert response.headers["X-Request-ID"] != bad


def test_unhandled_errors_log_the_id_they_return(caplog):
    def broken_db():
        raise RuntimeError("boom")

    app.dependency_overrides[get_db] = broken_db
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/api/categories", headers={"X-Request-ID": "trace-me"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 500
    assert "boom" not in response.text
    assert response.headers["X-Request-ID"] == "trace-me"
    assert "[request trace-me]" in caplog.text
