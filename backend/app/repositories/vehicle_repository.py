from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Vehicle


class VehicleRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_owned(self, user_id: int) -> list[Vehicle]:
        return list(
            self.db.scalars(
                select(Vehicle).where(Vehicle.user_id == user_id).order_by(Vehicle.id)
            )
        )

    def get_owned(self, user_id: int, vehicle_id: int) -> Vehicle | None:
        return self.db.scalar(
            select(Vehicle).where(
                Vehicle.id == vehicle_id,
                Vehicle.user_id == user_id,
            )
        )

    def save(self, vehicle: Vehicle) -> Vehicle:
        self.db.add(vehicle)
        self.db.commit()
        self.db.refresh(vehicle)
        return vehicle

    def delete(self, vehicle: Vehicle) -> None:
        self.db.delete(vehicle)
        self.db.commit()
