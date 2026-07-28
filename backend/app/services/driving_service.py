from __future__ import annotations

from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models import DrivingRecord
from app.repositories.record_repository import RecordRepository
from app.schemas.driving_record import (
    DrivingRecordCreate,
    DrivingRecordUpdate,
    MonthlySummary,
)
from app.services.vehicle_service import VehicleService

MONEY = Decimal("0.01")


def _month_range(month: str) -> tuple[date, date]:
    try:
        start = datetime.strptime(month, "%Y-%m").date()
    except ValueError as exc:
        raise ValueError("month 必须使用 YYYY-MM 格式") from exc
    if start.month == 12:
        end = date(start.year + 1, 1, 1)
    else:
        end = date(start.year, start.month + 1, 1)
    return start, end


class DrivingService:
    def __init__(self, db: Session):
        self.repo = RecordRepository(db)
        self.vehicles = VehicleService(db)

    def create(self, user_id: int, data: DrivingRecordCreate) -> DrivingRecord:
        self.vehicles.get(user_id, data.vehicle_id)
        return self.repo.add_driving(DrivingRecord(user_id=user_id, **data.model_dump()))

    def list(
        self, user_id: int, vehicle_id: int | None = None
    ) -> list[DrivingRecord]:
        if vehicle_id is not None:
            self.vehicles.get(user_id, vehicle_id)
        return self.repo.list_driving(user_id, vehicle_id)

    def get(self, user_id: int, record_id: int) -> DrivingRecord:
        record = self.repo.get_driving(user_id, record_id)
        if not record:
            raise NotFoundError("行驶记录不存在")
        return record

    def update(
        self, user_id: int, record_id: int, data: DrivingRecordUpdate
    ) -> DrivingRecord:
        record = self.get(user_id, record_id)
        changes = data.model_dump(exclude_unset=True)
        vehicle_id = changes.get("vehicle_id")
        if vehicle_id is not None:
            self.vehicles.get(user_id, vehicle_id)
        for name, value in changes.items():
            setattr(record, name, value)
        return self.repo.save_driving(record)

    def delete(self, user_id: int, record_id: int) -> None:
        self.repo.delete_driving(self.get(user_id, record_id))

    def monthly_summary(
        self, user_id: int, month: str, vehicle_id: int | None
    ) -> MonthlySummary:
        if vehicle_id is not None:
            self.vehicles.get(user_id, vehicle_id)
        start, end = _month_range(month)
        records = self.repo.list_driving(user_id, vehicle_id, start, end)
        total_distance = sum((r.distance for r in records), Decimal("0"))
        fuel_cost = sum((r.fuel_cost for r in records), Decimal("0"))
        charging_cost = sum((r.charging_cost for r in records), Decimal("0"))
        parking_cost = sum((r.parking_cost for r in records), Decimal("0"))
        toll_cost = sum((r.toll_cost for r in records), Decimal("0"))
        total_cost = fuel_cost + charging_cost + parking_cost + toll_cost
        consumption = [r.fuel_consumption for r in records if r.fuel_consumption is not None]
        average = (
            (sum(consumption, Decimal("0")) / len(consumption)).quantize(MONEY)
            if consumption
            else None
        )
        cost_per_km = (
            (total_cost / total_distance).quantize(MONEY, rounding=ROUND_HALF_UP)
            if total_distance > 0
            else None
        )
        return MonthlySummary(
            month=month,
            vehicle_id=vehicle_id,
            total_distance=total_distance.quantize(MONEY),
            trip_count=len(records),
            average_fuel_consumption=average,
            fuel_cost=fuel_cost.quantize(MONEY),
            charging_cost=charging_cost.quantize(MONEY),
            parking_cost=parking_cost.quantize(MONEY),
            toll_cost=toll_cost.quantize(MONEY),
            total_cost=total_cost.quantize(MONEY),
            cost_per_kilometer=cost_per_km,
        )

    def trends(
        self, user_id: int, vehicle_id: int, months: int = 6
    ) -> list[MonthlySummary]:
        self.vehicles.get(user_id, vehicle_id)
        today = date.today()
        year, month = today.year, today.month
        values: list[MonthlySummary] = []
        for offset in reversed(range(months)):
            absolute_month = year * 12 + month - 1 - offset
            target_year, target_month_zero = divmod(absolute_month, 12)
            month_text = f"{target_year:04d}-{target_month_zero + 1:02d}"
            values.append(self.monthly_summary(user_id, month_text, vehicle_id))
        return values
