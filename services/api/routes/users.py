"""Credential-only user management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from auth_security import get_current_user, hash_password
from database import create_user, delete_user, get_user_by_id, list_users, update_user
from models import UserCreate, UserPublic, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


def _public(user: dict) -> UserPublic:
    return UserPublic(
        id=user["id"],
        email=user["email"],
        role=user.get("role", "user"),
        is_active=user.get("is_active", True),
    )


@router.post("", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def create_user_route(user_data: UserCreate) -> UserPublic:
    """Create a regular user; administrative creation uses registration only."""
    try:
        user = create_user(user_data.email.strip(), hash_password(user_data.password))
    except ValueError:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    return _public(user)


@router.get("", response_model=list[UserPublic])
def list_users_route(
    _: dict = Depends(get_current_user),
) -> list[UserPublic]:
    return [_public(user) for user in list_users()]


@router.get("/{user_id}", response_model=UserPublic)
def get_user_route(
    user_id: str, _: dict = Depends(get_current_user)
) -> UserPublic:
    user = get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return _public(user)


@router.patch("/{user_id}", response_model=UserPublic)
def update_user_route(
    user_id: str,
    update_data: UserUpdate,
    current_user: dict = Depends(get_current_user),
) -> UserPublic:
    if str(current_user["id"]) != user_id:
        raise HTTPException(status_code=403, detail="Users may only update their own account")
    payload = update_data.model_dump(exclude_unset=True, exclude_none=True)
    if not payload:
        raise HTTPException(status_code=400, detail="No fields to update")
    if "password" in payload:
        raise HTTPException(
            status_code=400,
            detail="Use /auth/change-password to update your password.",
        )
    if ({"role", "is_active"} & payload.keys()) and current_user.get("role", "user") != "admin":
        raise HTTPException(status_code=403, detail="Only admins may change roles or account status")
    if "email" in payload and payload["email"] is not None:
        payload["email"] = payload["email"].strip()
    try:
        user = update_user(user_id, payload)
    except ValueError:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return _public(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_route(user_id: str, current_user: dict = Depends(get_current_user)) -> None:
    if str(current_user["id"]) != user_id:
        raise HTTPException(status_code=403, detail="Users may only delete their own account")
    if not delete_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")
