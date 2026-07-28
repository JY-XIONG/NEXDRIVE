import json

from langchain_core.tools import StructuredTool

from app.agent.context import AgentRuntimeContext
from app.agent.middleware import monitored_tool
from app.services.location_service import LocationService
from app.services.weather_service import WeatherService


def build_weather_tools(context: AgentRuntimeContext) -> list[StructuredTool]:
    @monitored_tool("get_user_location")
    async def get_user_location() -> str:
        """读取请求携带的浏览器坐标并查询真实地址，或返回用户手动输入的城市。"""
        if context.latitude is not None and context.longitude is not None:
            location = await LocationService().reverse_geocode(
                context.latitude, context.longitude
            )
            return json.dumps(
                {"ok": True, "source": "browser", **location.model_dump()},
                ensure_ascii=False,
            )
        if context.manual_city:
            return json.dumps(
                {"ok": True, "source": "manual", "city": context.manual_city},
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": False, "error": "没有浏览器定位或手动城市"},
            ensure_ascii=False,
        )

    @monitored_tool("get_weather")
    async def get_weather() -> str:
        """根据可信请求上下文查询和风天气，不接受模型自行提供的城市或坐标。"""
        latitude = context.latitude
        longitude = context.longitude
        if latitude is None or longitude is None:
            if not context.manual_city:
                return json.dumps(
                    {"ok": False, "error": "没有可用位置，无法查询天气"},
                    ensure_ascii=False,
                )
            latitude, longitude = await LocationService().city_coordinates(
                context.manual_city
            )
        weather = await WeatherService().current(latitude, longitude)
        return json.dumps(
            {
                "ok": True,
                "location_source": (
                    "browser" if context.latitude is not None else "amap_city"
                ),
                "weather": weather.model_dump(),
            },
            ensure_ascii=False,
        )

    return [
        StructuredTool.from_function(
            coroutine=get_user_location,
            name="get_user_location",
            description="获取用户真实位置或用户手动输入的城市，无参数。",
        ),
        StructuredTool.from_function(
            coroutine=get_weather,
            name="get_weather",
            description="使用可信请求位置查询真实天气，无参数。",
        ),
    ]
