from app.core.config import settings
from app.core.exceptions import EmailDejaUtilise
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import TokenRead, UserCreate


class AuthService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def register(self, payload: UserCreate) -> User:
        email = str(payload.email)
        if self.users.get_by_email(email) is not None:
            raise EmailDejaUtilise("Un compte existe déjà avec cet email")
        user = User(
            email=email,
            password_hash=hash_password(payload.password),
            display_name=payload.display_name,
        )
        return self.users.add(user)

    def authenticate(self, *, email: str, password: str) -> User | None:
        user = self.users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            return None
        return user

    def token_for(self, user_id: int) -> TokenRead:
        return TokenRead(
            access_token=create_access_token(user_id),
            token_type="bearer",
            expires_in=settings.jwt_expire_minutes * 60,
        )
