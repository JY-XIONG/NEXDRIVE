import logging

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import ConfigurationError, ExternalServiceError
from app.schemas.weather import LocationResponse

logger = logging.getLogger(__name__)


class LocationService:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    async def reverse_geocode(self, latitude: float, longitude: float) -> LocationResponse:
        if not self.settings.amap_web_key:
            raise ConfigurationError("缺少 AMAP_WEB_KEY，无法查询真实位置")
        params = {
            "key": self.settings.amap_web_key,
            "location": f"{longitude},{latitude}",
            "extensions": "base",
        }
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(8.0, connect=3.0)) as client:
                response = await client.get(
                    "https://restapi.amap.com/v3/geocode/regeo", params=params
                )
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.exception("高德逆地理编码请求失败")
            raise ExternalServiceError("位置服务暂时不可用") from exc
        if payload.get("status") != "1":
            logger.error("高德业务错误 infocode=%s", payload.get("infocode"))
            raise ExternalServiceError("位置服务返回业务错误")
        regeocode = payload.get("regeocode") or {}
        component = regeocode.get("addressComponent") or {}
        city_value = component.get("city")
        if isinstance(city_value, list):
            city = city_value[0] if city_value else None
        elif city_value:
            city = city_value
        else:
            city = None
        if not city:
            city = component.get("province")
        return LocationResponse(
            province=component.get("province") or None,
            city=city or None,
            district=component.get("district") or None,
            adcode=component.get("adcode") or None,
            formatted_address=regeocode.get("formatted_address") or None,
        )

    async def city_coordinates(self, city: str) -> tuple[float, float]:
        """Resolve a user-entered city with AMap, returning latitude and longitude."""
        if not self.settings.amap_web_key:
            raise ConfigurationError("缺少 AMAP_WEB_KEY，无法解析手动输入的城市")
        city = city.strip()
        if not city:
            raise ExternalServiceError("手动输入的城市不能为空")
        params = {
            "key": self.settings.amap_web_key,
            "address": city,
            "city": city,
        }
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(8.0, connect=3.0)
            ) as client:
                response = await client.get(
                    "https://restapi.amap.com/v3/geocode/geo", params=params
                )
                response.raise_for_status()
                payload = response.json()
        except httpx.TimeoutException as exc:
            logger.exception("高德城市解析请求超时")
            raise ExternalServiceError("城市位置查询超时") from exc
        except (httpx.HTTPError, ValueError) as exc:
            logger.exception("高德城市解析请求失败")
            raise ExternalServiceError("城市位置查询暂时不可用") from exc
        geocodes = payload.get("geocodes") or []
        if payload.get("status") != "1" or not geocodes:
            logger.error("高德城市解析业务错误 infocode=%s", payload.get("infocode"))
            raise ExternalServiceError("未找到该城市，请检查手动输入")
        location = str(geocodes[0].get("location") or "")
        try:
            longitude_text, latitude_text = location.split(",", maxsplit=1)
            return float(latitude_text), float(longitude_text)
        except (TypeError, ValueError) as exc:
            raise ExternalServiceError("城市位置服务返回了无效坐标") from exc
