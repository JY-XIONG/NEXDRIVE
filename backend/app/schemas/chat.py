from pydantic import Field, model_validator

from app.schemas.common import ORMModel, StrictInput


class ChatRequest(StrictInput):
    message: str = Field(min_length=1, max_length=5000)
    vehicle_id: int | None = Field(default=None, gt=0)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    accuracy: float | None = Field(default=None, ge=0)
    manual_city: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def complete_coordinates(self) -> "ChatRequest":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude 和 longitude 必须同时提供")
        return self


class MonthlyReportResponse(ORMModel):
    summary: dict[str, object]
    maintenance_records: list[dict[str, object]]
    ai_analysis: str | None
    ai_status: str
