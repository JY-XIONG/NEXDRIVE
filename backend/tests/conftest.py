import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

os.environ["JWT_SECRET_KEY"] = "nexdrive-test-only-secret-not-for-production"

from app.database.base import Base
from app.database.session import build_engine, get_db
from app.main import app


@pytest.fixture
def db(tmp_path) -> Generator[Session, None, None]:
    engine = build_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def client(db: Session) -> Generator[TestClient, None, None]:
    def override_db() -> Generator[Session, None, None]:
        yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register_and_login(
    client: TestClient,
    username: str = "driver01",
    email: str = "driver01@example.com",
) -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={"username": username, "email": email, "password": "safe-password-123"},
    )
    assert response.status_code == 201
    response = client.post(
        "/api/auth/login",
        json={"username": username, "password": "safe-password-123"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    return register_and_login(client)


@pytest.fixture
def vehicle_payload() -> dict:
    return {
        "brand": "示例品牌",
        "model": "示例车型",
        "model_year": 2024,
        "license_plate": None,
        "fuel_type": "汽油",
        "current_mileage": 12000,
        "purchase_date": "2024-01-10",
        "vin": None,
    }
