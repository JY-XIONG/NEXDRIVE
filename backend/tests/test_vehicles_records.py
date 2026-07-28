from datetime import date

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def _create_vehicle(
    client: TestClient, headers: dict[str, str], payload: dict
) -> dict:
    response = client.post("/api/vehicles", headers=headers, json=payload)
    assert response.status_code == 201
    return response.json()


def test_vehicle_crud(client: TestClient, auth_headers: dict, vehicle_payload: dict) -> None:
    vehicle = _create_vehicle(client, auth_headers, vehicle_payload)
    assert client.get("/api/vehicles", headers=auth_headers).json()[0]["id"] == vehicle["id"]
    response = client.put(
        f"/api/vehicles/{vehicle['id']}",
        headers=auth_headers,
        json={"current_mileage": 13000},
    )
    assert response.status_code == 200
    assert response.json()["current_mileage"] == "13000.00"
    assert (
        client.delete(f"/api/vehicles/{vehicle['id']}", headers=auth_headers).status_code
        == 204
    )
    assert client.get(f"/api/vehicles/{vehicle['id']}", headers=auth_headers).status_code == 404


def test_vehicle_validation_and_user_id_rejected(
    client: TestClient, auth_headers: dict, vehicle_payload: dict
) -> None:
    invalid = {**vehicle_payload, "current_mileage": -1}
    assert client.post("/api/vehicles", headers=auth_headers, json=invalid).status_code == 422
    injected = {**vehicle_payload, "user_id": 999}
    assert client.post("/api/vehicles", headers=auth_headers, json=injected).status_code == 422


def test_vehicle_isolation(client: TestClient, vehicle_payload: dict) -> None:
    first = register_and_login(client, "first", "first@example.com")
    vehicle = _create_vehicle(client, first, vehicle_payload)
    second = register_and_login(client, "second", "second@example.com")
    assert client.get("/api/vehicles", headers=second).json() == []
    assert client.get(f"/api/vehicles/{vehicle['id']}", headers=second).status_code == 404
    assert (
        client.put(
            f"/api/vehicles/{vehicle['id']}",
            headers=second,
            json={"current_mileage": 1},
        ).status_code
        == 404
    )


def test_maintenance_permissions_and_delete(
    client: TestClient, vehicle_payload: dict
) -> None:
    first = register_and_login(client, "owner", "owner@example.com")
    vehicle = _create_vehicle(client, first, vehicle_payload)
    response = client.post(
        "/api/maintenance",
        headers=first,
        json={
            "vehicle_id": vehicle["id"],
            "maintenance_date": "2026-07-01",
            "mileage": 12300,
            "item": "更换机油",
            "cost": 500,
            "service_provider": "门店",
            "remark": None,
        },
    )
    assert response.status_code == 201
    record_id = response.json()["id"]
    assert len(client.get("/api/maintenance", headers=first).json()) == 1
    second = register_and_login(client, "intruder", "intruder@example.com")
    assert (
        client.post(
            "/api/maintenance",
            headers=second,
            json={
                "vehicle_id": vehicle["id"],
                "maintenance_date": "2026-07-02",
                "mileage": 1,
                "item": "越权",
                "cost": 0,
            },
        ).status_code
        == 404
    )
    assert client.delete(f"/api/maintenance/{record_id}", headers=second).status_code == 404
    assert client.delete(f"/api/maintenance/{record_id}", headers=first).status_code == 204


def test_driving_summary_and_empty_summary(
    client: TestClient, auth_headers: dict, vehicle_payload: dict
) -> None:
    vehicle = _create_vehicle(client, auth_headers, vehicle_payload)
    empty = client.get(
        "/api/driving-records/monthly-summary",
        headers=auth_headers,
        params={"month": "2026-06", "vehicle_id": vehicle["id"]},
    ).json()
    assert empty["trip_count"] == 0
    assert empty["total_distance"] == "0.00"
    assert empty["cost_per_kilometer"] is None
    for payload in [
        {
            "record_date": "2026-07-03",
            "distance": 100,
            "fuel_consumption": 8,
            "fuel_cost": 80,
            "charging_cost": 0,
            "parking_cost": 10,
            "toll_cost": 10,
        },
        {
            "record_date": "2026-07-04",
            "distance": 50,
            "fuel_consumption": 6,
            "fuel_cost": 30,
            "charging_cost": 0,
            "parking_cost": 5,
            "toll_cost": 5,
        },
    ]:
        response = client.post(
            "/api/driving-records",
            headers=auth_headers,
            json={"vehicle_id": vehicle["id"], **payload},
        )
        assert response.status_code == 201
    summary = client.get(
        "/api/driving-records/monthly-summary",
        headers=auth_headers,
        params={"month": "2026-07", "vehicle_id": vehicle["id"]},
    ).json()
    assert summary["trip_count"] == 2
    assert summary["total_distance"] == "150.00"
    assert summary["average_fuel_consumption"] == "7.00"
    assert summary["total_cost"] == "140.00"
    assert summary["cost_per_kilometer"] == "0.93"
    assert date.today().year >= 2026


def test_structured_report_available_without_model_key(
    client: TestClient, auth_headers: dict, vehicle_payload: dict, monkeypatch
) -> None:
    def missing_model_key(*args, **kwargs) -> str:
        raise ValueError("缺少 DASHSCOPE_API_KEY，AI 分析未生成")

    monkeypatch.setattr(
        "app.services.report_service.ReportService.generate_ai_analysis",
        missing_model_key,
    )
    vehicle = _create_vehicle(client, auth_headers, vehicle_payload)
    response = client.get(
        "/api/reports/monthly",
        headers=auth_headers,
        params={
            "month": "2026-07",
            "vehicle_id": vehicle["id"],
            "generate_ai": "true",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["trip_count"] == 0
    assert payload["maintenance_records"] == []
    assert payload["ai_analysis"] is None
    assert "DASHSCOPE_API_KEY" in payload["ai_status"]
