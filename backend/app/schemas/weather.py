from pydantic import BaseModel, Field


class Coordinates(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class LocationResponse(BaseModel):
    province: str | None
    city: str | None
    district: str | None
    adcode: str | None
    formatted_address: str | None


class CurrentWeatherResponse(BaseModel):
    weather: str
    temperature: str
    feels_like: str
    humidity: str
    precipitation: str
    wind_direction: str
    wind_scale: str
    wind_speed: str
    visibility: str
    pressure: str
    observation_time: str
    update_time: str


class HourlyWeatherItem(BaseModel):
    time: str
    weather: str
    temperature: str
    precipitation_probability: str
    humidity: str
    wind_direction: str
    wind_scale: str


class HourlyWeatherResponse(BaseModel):
    update_time: str
    hours: list[HourlyWeatherItem]
