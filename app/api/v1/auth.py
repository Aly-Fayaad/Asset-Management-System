from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db
from app.schemas.auth import Token, UserCreate, UserOut
from app.schemas.common import APIResponse
from app.services.auth import AuthService

router = APIRouter()

@router.post("/login", response_model=Token)
async def login(
    db: AsyncSession = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends()
) -> Token:
    """Authenticate via username/password and return a JWT access token."""
    auth_service = AuthService(db)
    user = await auth_service.authenticate(form_data.username, form_data.password)
    return auth_service.create_token(user)

@router.post("/signup", response_model=APIResponse[UserOut], status_code=201)
async def signup(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db)
) -> APIResponse[UserOut]:
    """Register a new user account."""
    auth_service = AuthService(db)
    user = await auth_service.register(user_in)
    return APIResponse(
        data=UserOut.model_validate(user),
        message="User registered successfully."
    )
