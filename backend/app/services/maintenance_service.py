from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models import MaintenanceRecord
from app.repositories.record_repository import RecordRepository
from app.schemas.maintenance import MaintenanceCreate, MaintenanceUpdate
from app.services.vehicle_service import VehicleService


class MaintenanceService:
    def __init__(self, db: Session):
        self.repo = RecordRepository(db)
        self.vehicles = VehicleService(db)

    def create(self, user_id: int, data: MaintenanceCreate) -> MaintenanceRecord:
        self.vehicles.get(user_id, data.vehicle_id)
        record = MaintenanceRecord(user_id=user_id, **data.model_dump())
        return self.repo.add_maintenance(record)

    def list(
        self, user_id: int, vehicle_id: int | None = None
    ) -> list[MaintenanceRecord]:
        if vehicle_id is not None:
            self.vehicles.get(user_id, vehicle_id)
        return self.repo.list_maintenance(user_id, vehicle_id)

    def get(self, user_id: int, record_id: int) -> MaintenanceRecord:
        record = self.repo.get_maintenance(user_id, record_id)
        if not record:
            raise NotFoundError("保养记录不存在")
        return record

    def update(
        self, user_id: int, record_id: int, data: MaintenanceUpdate
    ) -> MaintenanceRecord:
        record = self.get(user_id, record_id)
        changes = data.model_dump(exclude_unset=True)
        vehicle_id = changes.get("vehicle_id")
        if vehicle_id is not None:
            self.vehicles.get(user_id, vehicle_id)
        for name, value in changes.items():
            setattr(record, name, value)
        return self.repo.save_maintenance(record)

    def delete(self, user_id: int, record_id: int) -> None:
        self.repo.delete_maintenance(self.get(user_id, record_id))
