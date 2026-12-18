"""Profile management endpoints; profile data is kept separate from users."""

from fastapi import APIRouter, Depends, HTTPException, status

from auth_security import get_current_user
from database import (
    create_profile,
    delete_profile,
    get_profile_by_user_id,
    get_user_by_id,
    update_profile,
)
from models import ProfileCreate, ProfilePublic, ProfileUpdate

router = APIRouter(prefix="/profiles", tags=["profiles"], dependencies=[Depends(get_current_user)])


def _ensure_user(user_id: str) -> None:
    if get_user_by_id(user_id) is None:
        raise HTTPException(status_code=404, detail="User not found")


@router.post("/{user_id}", response_model=ProfilePublic, status_code=status.HTTP_201_CREATED)
def create_profile_route(user_id: str, profile_data: ProfileCreate) -> ProfilePublic:
    _ensure_user(user_id)
    try:
        return ProfilePublic(**create_profile(user_id, profile_data.model_dump()))
    except ValueError:
        raise HTTPException(status_code=409, detail="A profile already exists for this account.")


@router.get("/{user_id}", response_model=ProfilePublic)
def get_profile_route(user_id: str) -> ProfilePublic:
    _ensure_user(user_id)
    profile = get_profile_by_user_id(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return ProfilePublic(**profile)


@router.patch("/{user_id}", response_model=ProfilePublic)
def update_profile_route(user_id: str, profile_data: ProfileUpdate) -> ProfilePublic:
    _ensure_user(user_id)
    payload = profile_data.model_dump(exclude_unset=True, exclude_none=True)
    if not payload:
        raise HTTPException(status_code=400, detail="No fields to update")
    profile = update_profile(user_id, payload)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return ProfilePublic(**profile)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_profile_route(user_id: str) -> None:
    _ensure_user(user_id)
    if not delete_profile(user_id):
        raise HTTPException(status_code=404, detail="Profile not found")
