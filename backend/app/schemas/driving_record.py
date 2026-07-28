from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.common import ORMModel, StrictInput


class DrivingRecordCreate(StrictInput):
    vehicle_id: int = Field(gt=0)
    record_date: date
    distance: Decimal = Field(ge=0, max_digits=12)
    fuel_consumption: Decimal | None = Field(default=None, ge=0, max_digits=8)
    fuel_cost: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12)
    charging_cost: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12)
    parking_cost: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12)
    toll_cost: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12)
    remark: str | None = Field(default=None, max_length=2000)


class DrivingRecordUpdate(StrictInput):
    vehicle_id: int | None = Field(default=None, gt=0)
    record_date: date | None = None
    distance: Decimal | None = Field(default=None, ge=0, max_digits=12)
    fuel_consumption: Decimal | None = Field(default=None, ge=0, max_digits=8)
    fuel_cost: Decimal | None = Field(default=None, ge=0, max_digits=12)
    charging_cost: Decimal | None = Field(default=None, ge=0, max_digits=12)
    parking_cost: Decimal | None = Field(default=None, ge=0, max_digits=12)
    toll_cost: Decimal | None = Field(default=None, ge=0, max_digits=12)
    remark: str | None = Field(default=None, max_length=2000)


class DrivingRecordResponse(ORMModel):
    id: int
    vehicle_id: int
    record_date: date
    distance: Decimal
    fuel_consumption: Decimal | None
    fuel_cost: Decimal
    charging_cost: Decimal
    parking_cost: Decimal
    toll_cost: Decimal
    remark: str | None
    created_at: datetime


class MonthlySummary(ORMModel):
    month: str
    vehicle_id: int | None
    total_distance: Decimal
    trip_count: int
    average_fuel_consumption: Decimal | None
    fuel_cost: Decimal
    charging_cost: Decimal
    parking_cost: Decimal
    toll_cost: Decimal
    total_cost: Decimal
    cost_per_kilometer: Decimal | None
