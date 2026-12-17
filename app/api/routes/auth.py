from fastapi import APIRouter, BackgroundTasks, status
from app.api.dependencies import CurrentUserDep, DbDep
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, Token, UserProfile
from app.services.auth import AuthService
from app.workers.tasks import send_welcome_email

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, db: DbDep, background_tasks: BackgroundTasks):
    """Register a new customer, seller, or administrator account."""
    service = AuthService(db)
    token = await service.register(data)
    # Trigger background welcome email asynchronously
    try:
        background_tasks.add_task(send_welcome_email, data.email, data.full_name)
    except Exception:
        pass
    return token

@router.post("/login", response_model=Token)
async def login(data: LoginRequest, db: DbDep):
    """Authenticate with email and password to receive a JWT access token."""
    service = AuthService(db)
    return await service.login(data)

@router.get("/me", response_model=UserProfile)
async def get_current_user_profile(current_user: CurrentUserDep):
    """Retrieve details of the currently authenticated user."""
    return current_user
