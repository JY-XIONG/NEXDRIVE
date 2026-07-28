from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    vehicles: Mapped[list["Vehicle"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Vehicle(TimestampMixin, Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    brand: Mapped[str] = mapped_column(String(80))
    model: Mapped[str] = mapped_column(String(80))
    model_year: Mapped[int]
    license_plate: Mapped[str | None] = mapped_column(String(30), nullable=True)
    fuel_type: Mapped[str] = mapped_column(String(30))
    current_mileage: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    purchase_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    vin: Mapped[str | None] = mapped_column(String(40), nullable=True)
    user: Mapped[User] = relationship(back_populates="vehicles")
    maintenance_records: Mapped[list["MaintenanceRecord"]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )
    driving_records: Mapped[list["DrivingRecord"]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="CASCADE"), index=True
    )
    maintenance_date: Mapped[date] = mapped_column(Date)
    mileage: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    item: Mapped[str] = mapped_column(String(200))
    cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    service_provider: Mapped[str | None] = mapped_column(String(200), nullable=True)
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    vehicle: Mapped[Vehicle] = relationship(back_populates="maintenance_records")


class DrivingRecord(Base):
    __tablename__ = "driving_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="CASCADE"), index=True
    )
    record_date: Mapped[date] = mapped_column(Date)
    distance: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    fuel_consumption: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    fuel_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    charging_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    parking_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    toll_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    vehicle: Mapped[Vehicle] = relationship(back_populates="driving_records")
