from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.schemas.auth import EmailCodeSend, UserRegister, UserLogin, TokenResponse, UserResponse
from app.services.auth import AuthService
from app.api.deps import get_current_user_id

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/send-code")
async def send_email_code(
    payload: EmailCodeSend,
    db: AsyncSession = Depends(get_db)
):
    """Send a verification code to the provided email."""
    service = AuthService(db)
    code, expires_at = await service.send_verification_code(payload.email)
    
    # In development, return the code for testing
    return {"message": "Verification code sent", "code": code}


@router.post("/register", response_model=TokenResponse)
async def register(
    payload: UserRegister,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user."""
    from app.core.security import hash_password
    from app.models.user import User
    from sqlalchemy import select
    
    # Check if user exists
    stmt = select(User).where((User.email == payload.email) | (User.username == payload.username))
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()
    
    if existing:
        if existing.email == payload.email:
            raise HTTPException(status_code=400, detail="Email already registered")
        raise HTTPException(status_code=400, detail="Username already taken")
    
    # Create user
    user = User(
        email=payload.email,
        username=payload.username,
        password_hash=hash_password(payload.password),
        is_email_verified=True
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Create tokens
    service = AuthService(db)
    access_token, refresh_token, _ = await service.create_tokens(user.id)
    
    return TokenResponse(access_token=access_token, token_type="bearer")


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: UserLogin,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Login with email and password."""
    service = AuthService(db)
    user = await service.authenticate_user(payload.email, payload.password)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Get client info
    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None

    access_token, refresh_token, session = await service.create_tokens(
        user.id,
        user_agent=user_agent,
        ip_address=ip_address
    )

    return TokenResponse(access_token=access_token, token_type="bearer")


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a new access token using a valid refresh token."""
    service = AuthService(db)
    new_access_token = await service.refresh_access_token(refresh_token)

    if not new_access_token:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    return TokenResponse(access_token=new_access_token, token_type="bearer")


@router.post("/logout")
async def logout(
    session_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Logout by revoking the session."""
    service = AuthService(db)
    success = await service.revoke_session(session_id)

    if not success:
        raise HTTPException(status_code=404, detail="Session not found")

    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
async def get_current_user(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Get the current authenticated user."""
    service = AuthService(db)
    user = await service.get_user_by_id(user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return UserResponse.model_validate(user)
