from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import DrivingRecord, MaintenanceRecord


class RecordRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_maintenance(
        self, user_id: int, vehicle_id: int | None = None
    ) -> list[MaintenanceRecord]:
        query = select(MaintenanceRecord).where(MaintenanceRecord.user_id == user_id)
        if vehicle_id is not None:
            query = query.where(MaintenanceRecord.vehicle_id == vehicle_id)
        return list(
            self.db.scalars(query.order_by(MaintenanceRecord.maintenance_date.desc()))
        )

    def get_maintenance(self, user_id: int, record_id: int) -> MaintenanceRecord | None:
        return self.db.scalar(
            select(MaintenanceRecord).where(
                MaintenanceRecord.id == record_id,
                MaintenanceRecord.user_id == user_id,
            )
        )

    def add_maintenance(self, record: MaintenanceRecord) -> MaintenanceRecord:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def save_maintenance(self, record: MaintenanceRecord) -> MaintenanceRecord:
        return self.add_maintenance(record)

    def delete_maintenance(self, record: MaintenanceRecord) -> None:
        self.db.delete(record)
        self.db.commit()

    def list_driving(
        self,
        user_id: int,
        vehicle_id: int | None = None,
        start: date | None = None,
        end: date | None = None,
    ) -> list[DrivingRecord]:
        query = select(DrivingRecord).where(DrivingRecord.user_id == user_id)
        if vehicle_id is not None:
            query = query.where(DrivingRecord.vehicle_id == vehicle_id)
        if start is not None:
            query = query.where(DrivingRecord.record_date >= start)
        if end is not None:
            query = query.where(DrivingRecord.record_date < end)
        return list(self.db.scalars(query.order_by(DrivingRecord.record_date.desc())))

    def get_driving(self, user_id: int, record_id: int) -> DrivingRecord | None:
        return self.db.scalar(
            select(DrivingRecord).where(
                DrivingRecord.id == record_id,
                DrivingRecord.user_id == user_id,
            )
        )

    def add_driving(self, record: DrivingRecord) -> DrivingRecord:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def save_driving(self, record: DrivingRecord) -> DrivingRecord:
        return self.add_driving(record)

    def delete_driving(self, record: DrivingRecord) -> None:
        self.db.delete(record)
        self.db.commit()
