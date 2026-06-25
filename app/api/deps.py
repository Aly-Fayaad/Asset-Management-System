from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.exceptions import AuthenticationException
from app.core.security import decode_token
from app.models.user import User
from app.repositories.user import UserRepository

# OAuth2 schema configuration referencing the login endpoint
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme)
) -> User:
    """Dependency to retrieve and validate the current authenticated user via JWT."""
    username = decode_token(token)
    if not username:
        raise AuthenticationException("Could not validate credentials.")

    user_repo = UserRepository(db)
    user = await user_repo.get_by_username(username)
    if not user:
        raise AuthenticationException("User not found.")

    return user
