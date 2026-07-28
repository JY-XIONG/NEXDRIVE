from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_health_and_docs(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/docs").status_code == 200
    assert "/api/auth/register" in client.get("/openapi.json").json()["paths"]


def test_register_login_and_me(client: TestClient) -> None:
    headers = register_and_login(client)
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["username"] == "driver01"
    assert "password_hash" not in response.json()


def test_duplicate_username_and_email(client: TestClient) -> None:
    register_and_login(client)
    duplicate_name = client.post(
        "/api/auth/register",
        json={
            "username": "driver01",
            "email": "other@example.com",
            "password": "safe-password-123",
        },
    )
    assert duplicate_name.status_code == 409
    duplicate_email = client.post(
        "/api/auth/register",
        json={
            "username": "other",
            "email": "driver01@example.com",
            "password": "safe-password-123",
        },
    )
    assert duplicate_email.status_code == 409


def test_wrong_password_and_protected_endpoint(client: TestClient) -> None:
    register_and_login(client)
    wrong = client.post(
        "/api/auth/login",
        json={"username": "driver01", "password": "wrong"},
    )
    assert wrong.status_code == 401
    assert client.get("/api/vehicles").status_code == 401
    assert (
        client.get("/api/vehicles", headers={"Authorization": "Bearer broken"}).status_code
        == 401
    )


def test_short_password_and_user_id_injection_rejected(client: TestClient) -> None:
    assert (
        client.post(
            "/api/auth/register",
            json={"username": "abc", "email": "a@b.com", "password": "short"},
        ).status_code
        == 422
    )
    response = client.post(
        "/api/auth/register",
        json={
            "username": "abc",
            "email": "a@b.com",
            "password": "long-enough",
            "user_id": 999,
        },
    )
    assert response.status_code == 422
