from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.common import ORMModel, StrictInput


class MaintenanceCreate(StrictInput):
    vehicle_id: int = Field(gt=0)
    maintenance_date: date
    mileage: Decimal = Field(ge=0, max_digits=12)
    item: str = Field(min_length=1, max_length=200)
    cost: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12)
    service_provider: str | None = Field(default=None, max_length=200)
    remark: str | None = Field(default=None, max_length=2000)


class MaintenanceUpdate(StrictInput):
    vehicle_id: int | None = Field(default=None, gt=0)
    maintenance_date: date | None = None
    mileage: Decimal | None = Field(default=None, ge=0, max_digits=12)
    item: str | None = Field(default=None, min_length=1, max_length=200)
    cost: Decimal | None = Field(default=None, ge=0, max_digits=12)
    service_provider: str | None = Field(default=None, max_length=200)
    remark: str | None = Field(default=None, max_length=2000)


class MaintenanceResponse(ORMModel):
    id: int
    vehicle_id: int
    maintenance_date: date
    mileage: Decimal
    item: str
    cost: Decimal
    service_provider: str | None
    remark: str | None
    created_at: datetime
