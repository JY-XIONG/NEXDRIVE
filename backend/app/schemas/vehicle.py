from datetime import date, datetime
from decimal import Decimal

from pydantic import Field, field_validator

from app.schemas.common import ORMModel, StrictInput


class VehicleBase(StrictInput):
    brand: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=80)
    model_year: int
    license_plate: str | None = Field(default=None, max_length=30)
    fuel_type: str = Field(min_length=1, max_length=30)
    current_mileage: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12)
    purchase_date: date | None = None
    vin: str | None = Field(default=None, max_length=40)

    @field_validator("model_year")
    @classmethod
    def valid_model_year(cls, value: int) -> int:
        upper = date.today().year + 1
        if value < 1886 or value > upper:
            raise ValueError(f"model_year 必须在 1886 到 {upper} 之间")
        return value

    @field_validator("license_plate", "vin")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class VehicleCreate(VehicleBase):
    """Validated payload used to create a vehicle."""


class VehicleUpdate(StrictInput):
    brand: str | None = Field(default=None, min_length=1, max_length=80)
    model: str | None = Field(default=None, min_length=1, max_length=80)
    model_year: int | None = None
    license_plate: str | None = Field(default=None, max_length=30)
    fuel_type: str | None = Field(default=None, min_length=1, max_length=30)
    current_mileage: Decimal | None = Field(default=None, ge=0, max_digits=12)
    purchase_date: date | None = None
    vin: str | None = Field(default=None, max_length=40)

    @field_validator("model_year")
    @classmethod
    def valid_model_year(cls, value: int | None) -> int | None:
        if value is not None and not 1886 <= value <= date.today().year + 1:
            raise ValueError("model_year 超出合理范围")
        return value


class VehicleResponse(ORMModel):
    id: int
    brand: str
    model: str
    model_year: int
    license_plate: str | None
    fuel_type: str
    current_mileage: Decimal
    purchase_date: date | None
    vin: str | None
    created_at: datetime
    updated_at: datetime
