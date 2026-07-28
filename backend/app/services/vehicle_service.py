from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models import Vehicle
from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.vehicle import VehicleCreate, VehicleUpdate


class VehicleService:
    def __init__(self, db: Session):
        self.repo = VehicleRepository(db)

    def list(self, user_id: int) -> list[Vehicle]:
        return self.repo.list_owned(user_id)

    def get(self, user_id: int, vehicle_id: int) -> Vehicle:
        vehicle = self.repo.get_owned(user_id, vehicle_id)
        if not vehicle:
            raise NotFoundError("车辆不存在")
        return vehicle

    def create(self, user_id: int, data: VehicleCreate) -> Vehicle:
        return self.repo.save(Vehicle(user_id=user_id, **data.model_dump()))

    def update(self, user_id: int, vehicle_id: int, data: VehicleUpdate) -> Vehicle:
        vehicle = self.get(user_id, vehicle_id)
        for name, value in data.model_dump(exclude_unset=True).items():
            setattr(vehicle, name, value)
        return self.repo.save(vehicle)

    def delete(self, user_id: int, vehicle_id: int) -> None:
        self.repo.delete(self.get(user_id, vehicle_id))
