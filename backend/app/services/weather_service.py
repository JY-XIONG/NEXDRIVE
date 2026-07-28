import logging

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import ConfigurationError, ExternalServiceError
from app.schemas.weather import (
    CurrentWeatherResponse,
    HourlyWeatherItem,
    HourlyWeatherResponse,
)

logger = logging.getLogger(__name__)


class WeatherService:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    async def _request(self, path: str, latitude: float, longitude: float) -> dict:
        if not self.settings.qweather_api_host or not self.settings.qweather_api_key:
            raise ConfigurationError(
                "缺少 QWEATHER_API_HOST 或 QWEATHER_API_KEY，无法查询真实天气"
            )
        headers = {"X-QW-Api-Key": self.settings.qweather_api_key}
        params = {"location": f"{longitude},{latitude}"}
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(8.0, connect=3.0)) as client:
                response = await client.get(
                    f"{self.settings.qweather_api_host}{path}",
                    params=params,
                    headers=headers,
                )
                response.raise_for_status()
                payload = response.json()
        except httpx.TimeoutException as exc:
            logger.exception("和风天气请求超时")
            raise ExternalServiceError("天气服务请求超时") from exc
        except (httpx.HTTPError, ValueError) as exc:
            logger.exception("和风天气请求失败")
            raise ExternalServiceError("天气服务暂时不可用") from exc
        if str(payload.get("code")) != "200":
            logger.error("和风天气业务错误 code=%s", payload.get("code"))
            raise ExternalServiceError("天气服务返回业务错误")
        return payload

    async def current(self, latitude: float, longitude: float) -> CurrentWeatherResponse:
        payload = await self._request("/v7/weather/now", latitude, longitude)
        now = payload.get("now") or {}
        return CurrentWeatherResponse(
            weather=now.get("text", ""),
            temperature=now.get("temp", ""),
            feels_like=now.get("feelsLike", ""),
            humidity=now.get("humidity", ""),
            precipitation=now.get("precip", ""),
            wind_direction=now.get("windDir", ""),
            wind_scale=now.get("windScale", ""),
            wind_speed=now.get("windSpeed", ""),
            visibility=now.get("vis", ""),
            pressure=now.get("pressure", ""),
            observation_time=now.get("obsTime", ""),
            update_time=payload.get("updateTime", ""),
        )

    async def city_coordinates(self, city: str) -> tuple[float, float]:
        if not self.settings.qweather_api_host or not self.settings.qweather_api_key:
            raise ConfigurationError(
                "缺少 QWEATHER_API_HOST 或 QWEATHER_API_KEY，无法查询城市位置"
            )
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(8.0, connect=3.0)) as client:
                response = await client.get(
                    f"{self.settings.qweather_api_host}/geo/v2/city/lookup",
                    params={"location": city, "number": 1},
                    headers={"X-QW-Api-Key": self.settings.qweather_api_key},
                )
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.exception("和风城市查询失败")
            raise ExternalServiceError("城市位置查询暂时不可用") from exc
        locations = payload.get("location") or []
        if str(payload.get("code")) != "200" or not locations:
            raise ExternalServiceError("未找到该城市，请检查手动输入")
        return float(locations[0]["lat"]), float(locations[0]["lon"])

    async def hourly(self, latitude: float, longitude: float) -> HourlyWeatherResponse:
        payload = await self._request("/v7/weather/24h", latitude, longitude)
        items = [
            HourlyWeatherItem(
                time=item.get("fxTime", ""),
                weather=item.get("text", ""),
                temperature=item.get("temp", ""),
                precipitation_probability=item.get("pop", ""),
                humidity=item.get("humidity", ""),
                wind_direction=item.get("windDir", ""),
                wind_scale=item.get("windScale", ""),
            )
            for item in payload.get("hourly", [])
        ]
        return HourlyWeatherResponse(update_time=payload.get("updateTime", ""), hours=items)
