from fastapi import APIRouter, Query, Response, status

from app.api.dependencies import CurrentUser, DbSession
from app.schemas.driving_record import (
    DrivingRecordCreate,
    DrivingRecordResponse,
    DrivingRecordUpdate,
    MonthlySummary,
)
from app.services.driving_service import DrivingService

router = APIRouter(prefix="/driving-records", tags=["行驶与费用"])


@router.post("", response_model=DrivingRecordResponse, status_code=status.HTTP_201_CREATED)
def create_record(
    data: DrivingRecordCreate, db: DbSession, current_user: CurrentUser
) -> DrivingRecordResponse:
    return DrivingRecordResponse.model_validate(
        DrivingService(db).create(current_user.id, data)
    )


@router.get("", response_model=list[DrivingRecordResponse])
def list_records(
    db: DbSession,
    current_user: CurrentUser,
    vehicle_id: int | None = Query(default=None, gt=0),
) -> list[DrivingRecordResponse]:
    return [
        DrivingRecordResponse.model_validate(item)
        for item in DrivingService(db).list(current_user.id, vehicle_id)
    ]


@router.get("/monthly-summary", response_model=MonthlySummary)
def monthly_summary(
    db: DbSession,
    current_user: CurrentUser,
    month: str = Query(pattern=r"^\d{4}-\d{2}$"),
    vehicle_id: int | None = Query(default=None, gt=0),
) -> MonthlySummary:
    return DrivingService(db).monthly_summary(current_user.id, month, vehicle_id)


@router.get("/trends", response_model=list[MonthlySummary])
def trends(
    db: DbSession,
    current_user: CurrentUser,
    vehicle_id: int = Query(gt=0),
    months: int = Query(default=6, ge=1, le=12),
) -> list[MonthlySummary]:
    return DrivingService(db).trends(current_user.id, vehicle_id, months)


@router.get("/{record_id}", response_model=DrivingRecordResponse)
def get_record(
    record_id: int, db: DbSession, current_user: CurrentUser
) -> DrivingRecordResponse:
    return DrivingRecordResponse.model_validate(
        DrivingService(db).get(current_user.id, record_id)
    )


@router.put("/{record_id}", response_model=DrivingRecordResponse)
def update_record(
    record_id: int,
    data: DrivingRecordUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> DrivingRecordResponse:
    return DrivingRecordResponse.model_validate(
        DrivingService(db).update(current_user.id, record_id, data)
    )


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: int, db: DbSession, current_user: CurrentUser
) -> Response:
    DrivingService(db).delete(current_user.id, record_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
