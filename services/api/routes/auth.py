"""Public authentication endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from auth_security import create_access_token, get_current_user, hash_password, verify_password
from database import create_user, get_user_by_email
from models import Token, UserCreate, UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])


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
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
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
