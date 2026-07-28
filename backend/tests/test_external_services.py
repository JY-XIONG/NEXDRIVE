import asyncio

import httpx
import pytest

from app.core.config import Settings
from app.core.exceptions import ConfigurationError, ExternalServiceError
from app.services.location_service import LocationService
from app.services.weather_service import WeatherService


def _patch_client(monkeypatch: pytest.MonkeyPatch, handler) -> None:
    original = httpx.AsyncClient
    transport = httpx.MockTransport(handler)

    def factory(*args, **kwargs):
        return original(transport=transport)

    monkeypatch.setattr(httpx, "AsyncClient", factory)


def test_location_mock_success(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "key=" in str(request.url)
        return httpx.Response(
            200,
            json={
                "status": "1",
                "regeocode": {
                    "formatted_address": "测试地址",
                    "addressComponent": {
                        "province": "北京市",
                        "city": [],
                        "district": "朝阳区",
                        "adcode": "110105",
                    },
                },
            },
        )

    _patch_client(monkeypatch, handler)
    settings = Settings(_env_file=None, amap_web_key="test-key")
    result = asyncio.run(LocationService(settings).reverse_geocode(39.9, 116.4))
    assert result.city == "北京市"
    assert result.adcode == "110105"


def test_location_business_error(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(
        monkeypatch,
        lambda _: httpx.Response(200, json={"status": "0", "infocode": "10001"}),
    )
    with pytest.raises(ExternalServiceError):
        asyncio.run(
            LocationService(Settings(_env_file=None, amap_web_key="x")).reverse_geocode(
                1, 1
            )
        )


def test_amap_city_coordinates_success(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/v3/geocode/geo")
        assert request.url.params["address"] == "南昌"
        return httpx.Response(
            200,
            json={
                "status": "1",
                "count": "1",
                "geocodes": [
                    {
                        "formatted_address": "江西省南昌市",
                        "location": "115.858198,28.682892",
                    }
                ],
            },
        )

    _patch_client(monkeypatch, handler)
    settings = Settings(_env_file=None, amap_web_key="test-key")
    latitude, longitude = asyncio.run(
        LocationService(settings).city_coordinates("南昌")
    )
    assert latitude == pytest.approx(28.682892)
    assert longitude == pytest.approx(115.858198)


def test_weather_mock_success(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "code": "200",
                "updateTime": "2026-07-25T10:00+08:00",
                "now": {
                    "text": "多云",
                    "temp": "28",
                    "feelsLike": "30",
                    "humidity": "70",
                    "precip": "0.0",
                    "windDir": "东风",
                    "windScale": "2",
                    "windSpeed": "8",
                    "vis": "20",
                    "pressure": "1005",
                    "obsTime": "2026-07-25T09:50+08:00",
                },
            },
        )

    _patch_client(monkeypatch, handler)
    settings = Settings(
        _env_file=None,
        qweather_api_host="https://weather.example",
        qweather_api_key="test-key",
    )
    result = asyncio.run(WeatherService(settings).current(39.9, 116.4))
    assert result.weather == "多云"
    assert result.temperature == "28"


def test_weather_timeout_and_missing_key(monkeypatch: pytest.MonkeyPatch) -> None:
    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    _patch_client(monkeypatch, timeout_handler)
    configured = Settings(
        _env_file=None,
        qweather_api_host="https://weather.example",
        qweather_api_key="test-key",
    )
    with pytest.raises(ExternalServiceError, match="超时"):
        asyncio.run(WeatherService(configured).current(1, 1))
    with pytest.raises(ConfigurationError, match="QWEATHER"):
        asyncio.run(WeatherService(Settings(_env_file=None)).current(1, 1))
    with pytest.raises(ConfigurationError, match="AMAP"):
        asyncio.run(LocationService(Settings(_env_file=None)).reverse_geocode(1, 1))
