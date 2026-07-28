import json
import os
from collections.abc import Iterator
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()


class ApiError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class ApiClient:
    def __init__(self, token: str | None = None):
        self.base_url = os.getenv("BACKEND_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
        self.token = token
        self.timeout = httpx.Timeout(20.0, connect=5.0)

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = httpx.request(
                method,
                f"{self.base_url}{path}",
                headers=self.headers,
                timeout=self.timeout,
                **kwargs,
            )
        except httpx.HTTPError as exc:
            raise ApiError("无法连接后端服务") from exc
        if response.status_code == 204:
            return None
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if response.is_error:
            detail = payload.get("detail") if isinstance(payload, dict) else response.text
            raise ApiError(str(detail or "请求失败"), response.status_code)
        return payload

    def register(self, username: str, email: str, password: str) -> dict:
        return self._request(
            "POST",
            "/api/auth/register",
            json={"username": username, "email": email, "password": password},
        )

    def login(self, username: str, password: str) -> dict:
        return self._request(
            "POST", "/api/auth/login", json={"username": username, "password": password}
        )

    def me(self) -> dict:
        return self._request("GET", "/api/auth/me")

    def vehicles(self) -> list[dict]:
        return self._request("GET", "/api/vehicles")

    def create_vehicle(self, data: dict) -> dict:
        return self._request("POST", "/api/vehicles", json=data)

    def update_vehicle(self, vehicle_id: int, data: dict) -> dict:
        return self._request("PUT", f"/api/vehicles/{vehicle_id}", json=data)

    def delete_vehicle(self, vehicle_id: int) -> None:
        self._request("DELETE", f"/api/vehicles/{vehicle_id}")

    def maintenance(self, vehicle_id: int | None = None) -> list[dict]:
        params = {"vehicle_id": vehicle_id} if vehicle_id else None
        return self._request("GET", "/api/maintenance", params=params)

    def create_maintenance(self, data: dict) -> dict:
        return self._request("POST", "/api/maintenance", json=data)

    def update_maintenance(self, record_id: int, data: dict) -> dict:
        return self._request("PUT", f"/api/maintenance/{record_id}", json=data)

    def delete_maintenance(self, record_id: int) -> None:
        self._request("DELETE", f"/api/maintenance/{record_id}")

    def driving_records(self, vehicle_id: int | None = None) -> list[dict]:
        params = {"vehicle_id": vehicle_id} if vehicle_id else None
        return self._request("GET", "/api/driving-records", params=params)

    def create_driving_record(self, data: dict) -> dict:
        return self._request("POST", "/api/driving-records", json=data)

    def update_driving_record(self, record_id: int, data: dict) -> dict:
        return self._request("PUT", f"/api/driving-records/{record_id}", json=data)

    def delete_driving_record(self, record_id: int) -> None:
        self._request("DELETE", f"/api/driving-records/{record_id}")

    def monthly_summary(self, month: str, vehicle_id: int | None) -> dict:
        params: dict[str, Any] = {"month": month}
        if vehicle_id:
            params["vehicle_id"] = vehicle_id
        return self._request("GET", "/api/driving-records/monthly-summary", params=params)

    def monthly_trends(self, vehicle_id: int, months: int = 6) -> list[dict]:
        return self._request(
            "GET",
            "/api/driving-records/trends",
            params={"vehicle_id": vehicle_id, "months": months},
        )

    def location(self, latitude: float, longitude: float) -> dict:
        return self._request(
            "GET",
            "/api/weather/location",
            params={"latitude": latitude, "longitude": longitude},
        )

    def current_weather(self, latitude: float, longitude: float) -> dict:
        return self._request(
            "GET",
            "/api/weather/current",
            params={"latitude": latitude, "longitude": longitude},
        )

    def hourly_weather(self, latitude: float, longitude: float) -> dict:
        return self._request(
            "GET",
            "/api/weather/hourly",
            params={"latitude": latitude, "longitude": longitude},
        )

    def system_status(self) -> dict:
        return self._request("GET", "/api/system/status")

    def rag_status(self) -> dict:
        return self._request("GET", "/api/system/rag-status")

    def monthly_report(self, month: str, vehicle_id: int, generate_ai: bool) -> dict:
        return self._request(
            "GET",
            "/api/reports/monthly",
            params={
                "month": month,
                "vehicle_id": vehicle_id,
                "generate_ai": str(generate_ai).lower(),
            },
        )

    def chat_stream(self, data: dict) -> Iterator[tuple[str, dict]]:
        try:
            with httpx.stream(
                "POST",
                f"{self.base_url}/api/chat/stream",
                headers={**self.headers, "Accept": "text/event-stream"},
                json=data,
                timeout=httpx.Timeout(180.0, connect=5.0),
            ) as response:
                if response.is_error:
                    raise ApiError(response.text, response.status_code)
                event = "message"
                lines: list[str] = []
                for line in response.iter_lines():
                    if not line:
                        if lines:
                            yield event, json.loads("\n".join(lines))
                        event, lines = "message", []
                    elif line.startswith("event:"):
                        event = line.removeprefix("event:").strip()
                    elif line.startswith("data:"):
                        lines.append(line.removeprefix("data:").strip())
        except httpx.HTTPError as exc:
            raise ApiError("SSE 连接中断") from exc
