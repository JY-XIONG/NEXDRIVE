import logging

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, db: Session):
        self.repo = UserRepository(db)

    def register(self, data: RegisterRequest) -> User:
        if self.repo.by_username(data.username):
            raise ConflictError("用户名已存在")
        if self.repo.by_email(str(data.email).lower()):
            raise ConflictError("邮箱已存在")
        user = User(
            username=data.username,
            email=str(data.email).lower(),
            password_hash=hash_password(data.password),
        )
        return self.repo.add(user)

    def login(self, data: LoginRequest) -> tuple[str, User]:
        user = self.repo.by_login(data.username)
        if not user or not verify_password(data.password, user.password_hash):
            logger.warning("用户认证失败")
            raise ValueError("用户名、邮箱或密码错误")
        return create_access_token(user.id), user

    def get_user(self, user_id: int) -> User | None:
        return self.repo.by_id(user_id)
