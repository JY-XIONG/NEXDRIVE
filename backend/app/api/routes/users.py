from fastapi import APIRouter

from app.api.dependencies import CurrentUser
from app.schemas.auth import UserResponse

router = APIRouter(prefix="/users", tags=["用户"])


@router.get("/me", response_model=UserResponse)
def current_user_profile(current_user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(current_user)
