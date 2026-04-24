import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple

from jose import jwt, JWTError
from sqlalchemy import select, update, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token
from app.models.user import User, UserSession, EmailVerification


class AuthService:
    """Service for authentication operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def send_verification_code(self, email: str, code_type: str = "register") -> Tuple[str, datetime]:
        """
        Generate and store a verification code for email.
        Returns the code and expiration datetime.
        """
        code = "".join([str(secrets.randbelow(10)) for _ in range(6)])
        expires_at = datetime.utcnow() + timedelta(minutes=15)

        # Check for existing unused verification
        stmt = select(EmailVerification).where(
            and_(
                EmailVerification.email == email,
                EmailVerification.code_type == code_type,
                EmailVerification.is_used == False
            )
        )
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing is not None:
            # Update existing record
            await self.db.execute(
                update(EmailVerification).where(
                    EmailVerification.id == existing.id
                ).values(code=code, expires_at=expires_at)
            )
        else:
            verification = EmailVerification(
                email=email,
                code=code,
                code_type=code_type,
                expires_at=expires_at,
                user_id=0  # Temporary until user is created
            )
            self.db.add(verification)

        await self.db.commit()

        # In production, send email here
        return code, expires_at

    async def verify_code(self, email: str, code: str, code_type: str = "register") -> bool:
        """Verify that the code is valid and not expired."""
        stmt = select(EmailVerification).where(
            and_(
                EmailVerification.email == email,
                EmailVerification.code == code,
                EmailVerification.code_type == code_type,
                EmailVerification.is_used == False
            )
        )
        result = await self.db.execute(stmt)
        verification = result.scalar_one_or_none()

        if verification is None:
            return False

        if verification.expires_at < datetime.utcnow():
            return False

        return True

    async def mark_code_used(self, email: str, code: str) -> None:
        """Mark a verification code as used."""
        await self.db.execute(
            update(EmailVerification).where(
                and_(
                    EmailVerification.email == email,
                    EmailVerification.code == code
                )
            ).values(is_used=True)
        )
        await self.db.commit()

    async def register_user(
        self,
        email: str,
        username: str,
        password: str,
        code: str
    ) -> Tuple[Optional[User], Optional[str]]:
        """
        Register a new user after verifying the email code.
        Returns (user, error_message).
        """
        # Verify the code first
        if not await self.verify_code(email, code, "register"):
            return None, "Invalid or expired verification code"

        # Check if email or username already exists
        stmt = select(User).where(
            (User.email == email) | (User.username == username)
        )
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing is not None:
            if existing.email == email:
                return None, "Email already registered"
            return None, "Username already taken"

        # Create new user
        user = User(
            email=email,
            username=username,
            password_hash=hash_password(password),
            is_email_verified=True
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)

        # Mark code as used
        await self.mark_code_used(email, code)

        await self.db.commit()

        return user, None

    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate user by email and password."""
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()

        if user is None:
            return None

        if not verify_password(password, user.password_hash):
            return None

        if not user.is_active:
            return None

        return user

    async def create_tokens(
        self,
        user_id: int,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> Tuple[str, str, UserSession]:
        """
        Create access and refresh tokens for a user.
        Returns (access_token, refresh_token, session).
        """
        access_token = create_access_token(user_id)
        refresh_token = create_refresh_token(user_id)

        # Create session record
        session = UserSession(
            user_id=user_id,
            refresh_token_hash=hash_password(refresh_token),
            user_agent=user_agent[:500] if user_agent else None,
            ip_address=ip_address,
            expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        )
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)

        return access_token, refresh_token, session

    async def verify_refresh_token(self, refresh_token: str) -> Optional[Tuple[int, int]]:
        """
        Verify a refresh token and return (user_id, session_id) if valid.
        Returns None if invalid or expired.
        """
        try:
            payload = jwt.decode(
                refresh_token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM]
            )
        except JWTError:
            return None

        if payload.get("type") != "refresh":
            return None

        user_id_str = payload.get("sub", "0")
        try:
            user_id = int(user_id_str)
        except (ValueError, TypeError):
            return None

        if user_id == 0:
            return None

        # Find the session
        stmt = select(UserSession).where(
            and_(
                UserSession.user_id == user_id,
                UserSession.is_revoked == False,
                UserSession.expires_at > datetime.utcnow()
            )
        )
        result = await self.db.execute(stmt)
        session = result.scalar_one_or_none()

        if session is None:
            return None

        if not verify_password(refresh_token, session.refresh_token_hash):
            return None

        return user_id, session.id

    async def refresh_access_token(self, refresh_token: str) -> Optional[str]:
        """
        Use a valid refresh token to get a new access token.
        Returns new access token or None if invalid.
        """
        token_data = await self.verify_refresh_token(refresh_token)
        if token_data is None:
            return None

        user_id, _ = token_data
        return create_access_token(user_id)

    async def revoke_session(self, session_id: int) -> bool:
        """Revoke a session by ID."""
        result = await self.db.execute(
            update(UserSession).where(
                UserSession.id == session_id
            ).values(is_revoked=True)
        )
        await self.db.commit()
        return result.rowcount > 0

    async def revoke_all_user_sessions(self, user_id: int) -> int:
        """Revoke all sessions for a user. Returns count of revoked sessions."""
        result = await self.db.execute(
            update(UserSession).where(
                and_(
                    UserSession.user_id == user_id,
                    UserSession.is_revoked == False
                )
            ).values(is_revoked=True)
        )
        await self.db.commit()
        return result.rowcount

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get a user by ID."""
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
