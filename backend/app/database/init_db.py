from app.database.base import Base
from app.database.session import engine
from app.models import DrivingRecord, MaintenanceRecord, User, Vehicle  # noqa: F401


def init_database() -> None:
    Base.metadata.create_all(bind=engine)
