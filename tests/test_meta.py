"""Service metadata, health and error envelope."""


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
