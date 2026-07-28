from fastapi import APIRouter, Response, status

from app.api.dependencies import CurrentUser, DbSession
from app.schemas.vehicle import VehicleCreate, VehicleResponse, VehicleUpdate
from app.services.vehicle_service import VehicleService

router = APIRouter(prefix="/vehicles", tags=["车辆"])


@router.post("", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
def create_vehicle(
    data: VehicleCreate, db: DbSession, current_user: CurrentUser
) -> VehicleResponse:
    return VehicleResponse.model_validate(VehicleService(db).create(current_user.id, data))


@router.get("", response_model=list[VehicleResponse])
def list_vehicles(db: DbSession, current_user: CurrentUser) -> list[VehicleResponse]:
    return [
        VehicleResponse.model_validate(item)
        for item in VehicleService(db).list(current_user.id)
    ]


@router.get("/{vehicle_id}", response_model=VehicleResponse)
def get_vehicle(
    vehicle_id: int, db: DbSession, current_user: CurrentUser
) -> VehicleResponse:
    return VehicleResponse.model_validate(
        VehicleService(db).get(current_user.id, vehicle_id)
    )


@router.put("/{vehicle_id}", response_model=VehicleResponse)
def update_vehicle(
    vehicle_id: int,
    data: VehicleUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> VehicleResponse:
    return VehicleResponse.model_validate(
        VehicleService(db).update(current_user.id, vehicle_id, data)
    )


@router.delete("/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vehicle(
    vehicle_id: int, db: DbSession, current_user: CurrentUser
) -> Response:
    VehicleService(db).delete(current_user.id, vehicle_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
