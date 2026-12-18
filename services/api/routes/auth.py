"""Public authentication endpoints."""

from datetime import datetime, timedelta, timezone
import hashlib
import logging
import os
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from auth_security import create_access_token, get_current_user, hash_password, verify_password
from database import (
    consume_password_reset_token,
    create_password_reset_token,
    create_user,
    discard_password_reset_token,
    get_user_by_email,
    invalidate_password_reset_tokens,
    update_user,
)
from models import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    PasswordMessage,
    ResetPasswordRequest,
    Token,
    UserCreate,
    UserPublic,
)

router = APIRouter(prefix="/auth", tags=["auth"])
PASSWORD_RESET_TOKEN_EXPIRE_MINUTES = 30
logger = logging.getLogger("trackflow.api.auth")


def _public(user: dict) -> UserPublic:
    return UserPublic(
        id=user["id"],
        email=user["email"],
        role=user.get("role", "user"),
        is_active=user.get("is_active", True),
    )


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate) -> UserPublic:
    """Register a regular user without requiring an existing bearer token."""
    try:
        user = create_user(user_data.email.strip(), hash_password(user_data.password))
    except ValueError:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    return _public(user)


@router.get("/me", response_model=UserPublic)
def get_me(current_user: dict = Depends(get_current_user)) -> UserPublic:
    """Return the authenticated user's public account record."""
    return _public(current_user)


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends()) -> Token:
    """Exchange valid email/password credentials for a signed bearer token."""
    user = get_user_by_email(form_data.username)
    if (
        user is None
        or not user.get("is_active", True)
        or not verify_password(form_data.password, user["hashed_password"])
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user["id"]))


def _send_password_reset_email(email: str, reset_url: str) -> None:
    """Send a reset email through Resend without exposing provider keys."""
    api_key = os.getenv("RESEND_API_KEY")
    sender = os.getenv("RESEND_FROM_EMAIL", "onboarding@resend.dev")
    if not api_key:
        raise RuntimeError("RESEND_API_KEY is not configured")

    import httpx

    response = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "from": sender,
            "to": [email],
            "subject": "Reset your TrackFlow password",
            "text": (
                "We received a request to reset your TrackFlow password. "
                f"Use this link within {PASSWORD_RESET_TOKEN_EXPIRE_MINUTES} minutes: {reset_url}\n\n"
                "If you did not request this, you can ignore this email."
            ),
        },
        timeout=10.0,
    )
    response.raise_for_status()


@router.post("/forgot-password", response_model=PasswordMessage)
def forgot_password(request: ForgotPasswordRequest) -> PasswordMessage:
    """Send a generic recovery response and email a one-use link when possible."""
    generic_message = "If that address is in our system, you'll receive a password reset link."
    user = get_user_by_email(str(request.email).strip())
    if user and user.get("is_active", True):
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=PASSWORD_RESET_TOKEN_EXPIRE_MINUTES
        )
        create_password_reset_token(user["id"], token_hash, expires_at.isoformat())
        frontend_url = os.getenv("FRONTEND_BASE_URL", "http://127.0.0.1:3000").rstrip("/")
        reset_url = f"{frontend_url}/reset-password?token={raw_token}"
        try:
            _send_password_reset_email(user["email"], reset_url)
        except Exception as exc:
            discard_password_reset_token(token_hash)
            # Do not reveal delivery or account existence through the API.
            logger.warning("Password reset delivery failed (%s)", type(exc).__name__)
    return PasswordMessage(message=generic_message)


@router.post("/reset-password", response_model=PasswordMessage)
def reset_password(request: ResetPasswordRequest) -> PasswordMessage:
    """Validate and consume a reset token while updating its account password."""
    token_hash = hashlib.sha256(request.token.encode("utf-8")).hexdigest()
    if not consume_password_reset_token(token_hash, hash_password(request.new_password)):
        raise HTTPException(status_code=400, detail="This password reset link is invalid or expired.")
    return PasswordMessage(message="Password updated successfully.")


@router.post("/change-password", response_model=PasswordMessage)
def change_password(
    request: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
) -> PasswordMessage:
    """Verify the signed-in user's current password and replace it."""
    if not verify_password(request.current_password, current_user["hashed_password"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    updated = update_user(
        current_user["id"], {"hashed_password": hash_password(request.new_password)}
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Account not found.")
    invalidate_password_reset_tokens(current_user["id"])
    return PasswordMessage(message="Password updated successfully.")
