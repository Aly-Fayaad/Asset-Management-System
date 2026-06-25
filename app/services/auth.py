from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import verify_password, get_password_hash, create_access_token
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import Token, UserCreate
from app.core.exceptions import AuthenticationException, DuplicateEntityException

class AuthService:
    """Service class handling Authentication & User workflows."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    async def authenticate(self, username: str, password: str) -> User:
        """Authenticate user credentials."""
        user = await self.user_repo.get_by_username(username)
        if not user or not verify_password(password, user.hashed_password):
            raise AuthenticationException("Invalid username or password.")
        return user

    def create_token(self, user: User) -> Token:
        """Generate JWT bearer token for the authenticated user."""
        token = create_access_token(subject=user.username)
        return Token(access_token=token, token_type="bearer")

    async def register(self, user_in: UserCreate) -> User:
        """Register a new user after checking username availability."""
        existing_user = await self.user_repo.get_by_username(user_in.username)
        if existing_user:
            raise DuplicateEntityException("Username already exists.")

        new_user = User(
            username=user_in.username,
            hashed_password=get_password_hash(user_in.password)
        )
        await self.user_repo.create(new_user)
        return new_user

    async def seed_admin(self, username: str, password: str) -> None:
        """Seed a default administrative user if no users are registered."""
        existing_user = await self.user_repo.get_by_username(username)
        if not existing_user:
            admin_user = User(
                username=username,
                hashed_password=get_password_hash(password)
            )
            await self.user_repo.create(admin_user)
            await self.db.commit()
            print(f"Seeded admin user: '{username}'")
