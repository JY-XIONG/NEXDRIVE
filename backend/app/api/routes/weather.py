from fastapi import APIRouter, Query

from app.api.dependencies import CurrentUser
from app.schemas.weather import (
    CurrentWeatherResponse,
    HourlyWeatherResponse,
    LocationResponse,
)
from app.services.location_service import LocationService
from app.services.weather_service import WeatherService

router = APIRouter(prefix="/weather", tags=["位置与天气"])


@router.get("/location", response_model=LocationResponse)
async def location(
    current_user: CurrentUser,
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
) -> LocationResponse:
    return await LocationService().reverse_geocode(latitude, longitude)


@router.get("/current", response_model=CurrentWeatherResponse)
async def current_weather(
    current_user: CurrentUser,
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
) -> CurrentWeatherResponse:
    return await WeatherService().current(latitude, longitude)


@router.get("/hourly", response_model=HourlyWeatherResponse)
async def hourly_weather(
    current_user: CurrentUser,
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
) -> HourlyWeatherResponse:
    return await WeatherService().hourly(latitude, longitude)
