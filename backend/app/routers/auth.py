"""Authentication routes (stub).

Provides register, login, and get-current-user endpoints.
This is a functional stub — passwords are hashed and JWTs are issued,
but rate limiting, email verification, and password policies are
deferred to later phases.
"""

from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, status
from jose import jwt
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.user import User, UserRole

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ─── Request / Response Schemas ───


class RegisterRequest(BaseModel):
    """Schema for user registration."""

    email: EmailStr
    password: str
    full_name: str = ""
    role: UserRole = UserRole.investigator


class LoginRequest(BaseModel):
    """Schema for user login."""

    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Schema for JWT token response."""

    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    role: str


class UserResponse(BaseModel):
    """Schema for user profile response."""

    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


# ─── Helpers ───


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt.

    Args:
        password: The plaintext password to hash.

    Returns:
        The bcrypt-hashed password string.
    """
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plaintext password against a bcrypt hash.

    Args:
        plain: The plaintext password to check.
        hashed: The stored bcrypt hash to compare against.

    Returns:
        True if the password matches, False otherwise.
    """
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(data: dict) -> str:
    """Create a JWT access token with an expiration time.

    Args:
        data: The payload data to encode in the token.

    Returns:
        The encoded JWT string.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


# ─── Routes ───


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Register a new user account.

    Creates a user with a hashed password and returns a JWT token.

    Args:
        request: Registration details (email, password, name, role).
        db: Database session (injected).

    Returns:
        TokenResponse with JWT access token and user info.

    Raises:
        HTTPException 400: If email is already registered.
    """
    result = await db.execute(select(User).where(User.email == request.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    user = User(
        email=request.email,
        hashed_password=hash_password(request.password),
        full_name=request.full_name,
        role=request.role,
    )
    db.add(user)
    await db.flush()

    token = create_access_token({"sub": user.id, "email": user.email, "role": user.role.value})

    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        role=user.role.value,
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate a user and return a JWT token.

    Args:
        request: Login credentials (email, password).
        db: Database session (injected).

    Returns:
        TokenResponse with JWT access token and user info.

    Raises:
        HTTPException 401: If credentials are invalid.
    """
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    token = create_access_token({"sub": user.id, "email": user.email, "role": user.role.value})

    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        role=user.role.value,
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token: str = Depends(lambda: None),  # Placeholder — replaced by middleware
) -> UserResponse:
    """Get the currently authenticated user's profile.

    The actual user extraction happens in the auth middleware.
    This route reads the user from request state.

    Args:
        db: Database session (injected).
        token: Placeholder dependency (auth handled by middleware).

    Returns:
        UserResponse with the current user's profile data.

    Raises:
        HTTPException 401: If the token is invalid or user not found.
    """
    # This will be properly wired when middleware injects the user
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated — requires auth middleware",
    )
