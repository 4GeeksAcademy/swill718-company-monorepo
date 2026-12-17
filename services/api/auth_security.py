"""Password hashing and JWT authentication helpers."""

from datetime import datetime, timedelta, timezone
import os
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from database import get_user_by_id


ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a supplied password against its stored bcrypt hash."""
    return password_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    """Return a one-way bcrypt hash for a password."""
    return password_context.hash(password)


def _secret_key() -> str:
    secret_key = os.getenv("JWT_SECRET_KEY")
    if not secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured; set JWT_SECRET_KEY.",
        )
    return secret_key


def create_access_token(subject: str) -> str:
    """Create a signed JWT containing the TinyDB user id and expiration."""
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(
        {"sub": subject, "exp": expires_at},
        _secret_key(),
        algorithm=ALGORITHM,
    )


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict[str, Any]:
    """Decode a bearer token and return its current TinyDB user record."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, _secret_key(), algorithms=[ALGORITHM])
        subject = payload.get("sub")
        if not isinstance(subject, str) or not subject:
            raise unauthorized
    except JWTError as exc:
        raise unauthorized from exc

    user = get_user_by_id(subject)
    if user is None or not user.get("is_active", True):
        raise unauthorized
    return user
