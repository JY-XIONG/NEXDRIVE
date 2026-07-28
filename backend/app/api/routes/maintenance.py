from fastapi import APIRouter, Query, Response, status

from app.api.dependencies import CurrentUser, DbSession
from app.schemas.maintenance import (
    MaintenanceCreate,
    MaintenanceResponse,
    MaintenanceUpdate,
)
from app.services.maintenance_service import MaintenanceService

router = APIRouter(prefix="/maintenance", tags=["保养记录"])


@router.post("", response_model=MaintenanceResponse, status_code=status.HTTP_201_CREATED)
def create_record(
    data: MaintenanceCreate, db: DbSession, current_user: CurrentUser
) -> MaintenanceResponse:
    return MaintenanceResponse.model_validate(
        MaintenanceService(db).create(current_user.id, data)
    )


@router.get("", response_model=list[MaintenanceResponse])
def list_records(
    db: DbSession,
    current_user: CurrentUser,
    vehicle_id: int | None = Query(default=None, gt=0),
) -> list[MaintenanceResponse]:
    return [
        MaintenanceResponse.model_validate(item)
        for item in MaintenanceService(db).list(current_user.id, vehicle_id)
    ]


@router.get("/{record_id}", response_model=MaintenanceResponse)
def get_record(
    record_id: int, db: DbSession, current_user: CurrentUser
) -> MaintenanceResponse:
    return MaintenanceResponse.model_validate(
        MaintenanceService(db).get(current_user.id, record_id)
    )


@router.put("/{record_id}", response_model=MaintenanceResponse)
def update_record(
    record_id: int,
    data: MaintenanceUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> MaintenanceResponse:
    return MaintenanceResponse.model_validate(
        MaintenanceService(db).update(current_user.id, record_id, data)
    )


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: int, db: DbSession, current_user: CurrentUser
) -> Response:
    MaintenanceService(db).delete(current_user.id, record_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
