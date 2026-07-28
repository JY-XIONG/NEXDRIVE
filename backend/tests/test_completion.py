from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def _vehicle(client: TestClient, headers: dict[str, str], payload: dict) -> dict:
    response = client.post("/api/vehicles", headers=headers, json=payload)
    assert response.status_code == 201
    return response.json()


def test_record_updates_trends_and_ownership(
    client: TestClient, vehicle_payload: dict
) -> None:
    owner = register_and_login(client, "record_owner", "record_owner@example.com")
    vehicle = _vehicle(client, owner, vehicle_payload)
    maintenance = client.post(
        "/api/maintenance",
        headers=owner,
        json={
            "vehicle_id": vehicle["id"],
            "maintenance_date": "2026-07-01",
            "mileage": 12000,
            "item": "基础检查",
            "cost": 100,
        },
    ).json()
    driving = client.post(
        "/api/driving-records",
        headers=owner,
        json={
            "vehicle_id": vehicle["id"],
            "record_date": "2026-07-02",
            "distance": 100,
            "fuel_cost": 50,
            "charging_cost": 0,
            "parking_cost": 10,
            "toll_cost": 0,
        },
    ).json()
    updated_maintenance = client.put(
        f"/api/maintenance/{maintenance['id']}",
        headers=owner,
        json={"item": "更换机油", "cost": 500},
    )
    assert updated_maintenance.status_code == 200
    assert updated_maintenance.json()["item"] == "更换机油"
    updated_driving = client.put(
        f"/api/driving-records/{driving['id']}",
        headers=owner,
        json={"distance": 120, "fuel_cost": 60},
    )
    assert updated_driving.status_code == 200
    assert updated_driving.json()["distance"] == "120.00"

    intruder = register_and_login(client, "record_intruder", "record_intruder@example.com")
    assert (
        client.put(
            f"/api/maintenance/{maintenance['id']}",
            headers=intruder,
            json={"cost": 1},
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/driving-records/{driving['id']}", headers=intruder
        ).status_code
        == 404
    )
    assert (
        client.put(
            f"/api/driving-records/{driving['id']}",
            headers=intruder,
            json={"distance": 1},
        ).status_code
        == 404
    )
    trends = client.get(
        "/api/driving-records/trends",
        headers=owner,
        params={"vehicle_id": vehicle["id"], "months": 6},
    )
    assert trends.status_code == 200
    assert len(trends.json()) == 6


def test_vehicle_delete_cascades_records(
    client: TestClient, auth_headers: dict, vehicle_payload: dict, db
) -> None:
    from app.models import DrivingRecord, MaintenanceRecord

    vehicle = _vehicle(client, auth_headers, vehicle_payload)
    client.post(
        "/api/maintenance",
        headers=auth_headers,
        json={
            "vehicle_id": vehicle["id"],
            "maintenance_date": "2026-07-01",
            "mileage": 1,
            "item": "测试",
            "cost": 0,
        },
    )
    client.post(
        "/api/driving-records",
        headers=auth_headers,
        json={
            "vehicle_id": vehicle["id"],
            "record_date": "2026-07-01",
            "distance": 0,
        },
    )
    assert client.delete(
        f"/api/vehicles/{vehicle['id']}", headers=auth_headers
    ).status_code == 204
    assert db.query(MaintenanceRecord).count() == 0
    assert db.query(DrivingRecord).count() == 0


def test_system_status_is_authenticated_and_secret_free(
    client: TestClient, auth_headers: dict
) -> None:
    assert client.get("/api/system/status").status_code == 401
    response = client.get("/api/system/status", headers=auth_headers)
    assert response.status_code == 200
    payload = response.json()
    assert payload["fastapi_connected"] is True
    assert payload["database_connected"] is True
    assert payload["database_tables_initialized"] is True
    serialized = response.text.lower()
    assert "jwt_secret_key" not in serialized
    assert "api_key" not in serialized
    rag = client.get("/api/system/rag-status", headers=auth_headers)
    assert rag.status_code == 200
    assert {
        "initialized",
        "document_count",
        "vector_count",
        "last_initialized_at",
        "embedding_model",
        "configuration_complete",
    }.issubset(rag.json())


def test_demo_seed_is_idempotent(db, monkeypatch) -> None:
    from sqlalchemy.orm import sessionmaker

    from app.scripts import seed_demo_data

    factory = sessionmaker(bind=db.get_bind(), autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(seed_demo_data, "SessionLocal", factory)
    monkeypatch.setattr(seed_demo_data, "init_database", lambda: None)
    first = seed_demo_data.seed()
    second = seed_demo_data.seed()
    assert first["created_users"] == 1
    assert first["created_vehicles"] == 1
    assert first["created_driving_records"] == 6
    assert first["created_maintenance_records"] == 2
    assert second == {
        "created_users": 0,
        "created_vehicles": 0,
        "created_driving_records": 0,
        "created_maintenance_records": 0,
    }


def test_full_demo_seed_targets_existing_user_and_is_idempotent(
    client: TestClient,
    auth_headers: dict[str, str],
    vehicle_payload: dict,
    db,
    monkeypatch,
) -> None:
    from sqlalchemy.orm import sessionmaker

    from app.models import DrivingRecord, MaintenanceRecord, User, Vehicle
    from app.scripts import seed_demo_data

    _vehicle(client, auth_headers, vehicle_payload)
    factory = sessionmaker(bind=db.get_bind(), autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(seed_demo_data, "SessionLocal", factory)
    monkeypatch.setattr(seed_demo_data, "init_database", lambda: None)

    first = seed_demo_data.seed_full_demo_for_user("driver01")
    second = seed_demo_data.seed_full_demo_for_user("driver01")

    user = db.query(User).filter(User.username == "driver01").one()
    assert first == {
        "created_users": 0,
        "created_vehicles": 2,
        "created_driving_records": 54,
        "created_maintenance_records": 18,
    }
    assert second == {
        "created_users": 0,
        "created_vehicles": 0,
        "created_driving_records": 0,
        "created_maintenance_records": 0,
    }
    assert db.query(Vehicle).filter(Vehicle.user_id == user.id).count() == 3
    assert (
        db.query(DrivingRecord).filter(DrivingRecord.user_id == user.id).count()
        == 54
    )
    assert (
        db.query(MaintenanceRecord)
        .filter(MaintenanceRecord.user_id == user.id)
        .count()
        == 18
    )
