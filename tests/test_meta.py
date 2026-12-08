"""Service metadata, health and error envelope."""

from sqlalchemy.exc import OperationalError

from app.core.deps import get_db
from app.main import app


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_links_to_the_docs(client):
    assert client.get("/").json()["docs"] == "/docs"


def test_errors_use_the_detail_envelope(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_validation_errors_are_one_readable_sentence(client):
    response = client.post("/api/auth/login", json={"email": "nope", "password": "x"})
    assert response.status_code == 422
    assert response.json()["detail"].startswith("email: ")


def test_ready_when_the_database_answers(client):
    response = client.get("/api/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_not_ready_when_the_database_is_down(client):
    class BrokenSession:
        def execute(self, *_args):
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    app.dependency_overrides[get_db] = BrokenSession
    try:
        response = client.get("/api/health/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_large_responses_are_compressed(client, make_product):
    for _ in range(5):
        make_product(description="A long description. " * 20)

    assert client.get("/api/products").headers["content-encoding"] == "gzip"
    assert "content-encoding" not in client.get("/api/health").headers

    plain = client.get("/api/products", headers={"Accept-Encoding": "identity"})
    assert "content-encoding" not in plain.headers
