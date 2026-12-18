"""Pydantic models for the Supplier Management API."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


VALID_CATEGORIES = [
    "carrier_last_mile",
    "carrier_international",
    "warehouse_supplies",
    "packaging_materials",
    "reverse_logistics",
    "fleet_maintenance",
    "it_and_wms_software",
    "cleaning_and_facilities"
]

VALID_STATUSES = ["active", "suspended"]
VALID_COUNTRIES = ["USA", "Spain"]
VALID_CURRENCIES = ["USD", "EUR"]
VALID_USER_ROLES = ["admin", "manager", "user"]


def _validate_bcrypt_password_length(value: Optional[str]) -> Optional[str]:
    if value is not None and len(value.encode("utf-8")) > 72:
        raise ValueError("password must be at most 72 UTF-8 bytes for bcrypt")
    return value


class SupplierBase(BaseModel):
    """Base supplier model with common fields."""

    name: str = Field(..., min_length=1, description="Supplier trade name")
    country: str = Field(..., description="Contract country: 'USA' or 'Spain'")
    categories: List[str] = Field(
        ..., min_items=1, description="Type of service or product supplied"
    )
    rate_per_shipment: float = Field(
        ..., gt=0, description="Current rate per shipment or service unit"
    )
    currency: str = Field(..., description="'USD' for USA, 'EUR' for Spain")
    status: str = Field(
        default="active", description="Supplier status: 'active' or 'suspended'"
    )
    service_zone: Optional[str] = Field(
        default=None, description="Supplier coverage zone"
    )
    contact_email: Optional[str] = Field(
        default=None, description="Supplier contact email"
    )
    notes: Optional[str] = Field(default=None, description="Operations team notes")

    @field_validator("country")
    @classmethod
    def validate_country(cls, v):
        """Validate country is USA or Spain."""
        if v not in VALID_COUNTRIES:
            raise ValueError(
                f"country must be one of {VALID_COUNTRIES}, got '{v}'"
            )
        return v

    @field_validator("categories", mode="before")
    @classmethod
    def validate_categories(cls, v):
        """Validate all categories are in the valid list."""
        if not isinstance(v, list):
            raise ValueError("categories must be a list")
        if not v:
            raise ValueError("categories must have at least one item")
        invalid = [cat for cat in v if cat not in VALID_CATEGORIES]
        if invalid:
            raise ValueError(
                f"Invalid categories: {invalid}. Valid categories: {VALID_CATEGORIES}"
            )
        return v

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v):
        """Validate currency is USD or EUR."""
        if v not in VALID_CURRENCIES:
            raise ValueError(
                f"currency must be one of {VALID_CURRENCIES}, got '{v}'"
            )
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        """Validate status is active or suspended."""
        if v not in VALID_STATUSES:
            raise ValueError(
                f"status must be one of {VALID_STATUSES}, got '{v}'"
            )
        return v

    @field_validator("country", "currency")
    @classmethod
    def validate_country_currency_match(cls, v, info):
        """Validate currency matches country."""
        if info.field_name == "currency":
            country = info.data.get("country")
            if country:
                if country == "USA" and v != "USD":
                    raise ValueError(
                        f"USA suppliers must use USD currency, got '{v}'"
                    )
                if country == "Spain" and v != "EUR":
                    raise ValueError(
                        f"Spain suppliers must use EUR currency, got '{v}'"
                    )
        return v


class SupplierCreate(SupplierBase):
    """Model for creating a new supplier."""

    pass


class SupplierUpdate(BaseModel):
    """Model for updating a supplier."""

    name: Optional[str] = None
    country: Optional[str] = None
    categories: Optional[List[str]] = None
    rate_per_shipment: Optional[float] = None
    currency: Optional[str] = None
    status: Optional[str] = None
    service_zone: Optional[str] = None
    contact_email: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("categories", mode="before")
    @classmethod
    def validate_categories(cls, v):
        """Validate all categories are in the valid list if provided."""
        if v is None:
            return v
        if not isinstance(v, list):
            raise ValueError("categories must be a list")
        if not v:
            raise ValueError("categories must have at least one item")
        invalid = [cat for cat in v if cat not in VALID_CATEGORIES]
        if invalid:
            raise ValueError(
                f"Invalid categories: {invalid}. Valid categories: {VALID_CATEGORIES}"
            )
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        """Validate status is active or suspended if provided."""
        if v is None:
            return v
        if v not in VALID_STATUSES:
            raise ValueError(
                f"status must be one of {VALID_STATUSES}, got '{v}'"
            )
        return v

    @field_validator("rate_per_shipment")
    @classmethod
    def validate_rate(cls, v):
        """Validate rate is positive if provided."""
        if v is not None and v <= 0:
            raise ValueError("rate_per_shipment must be greater than 0")
        return v


class Supplier(SupplierBase):
    """Complete supplier model with system-generated fields."""

    id: str = Field(..., description="Unique supplier ID")
    updated_at: datetime = Field(
        ..., description="Timestamp of the last rate update"
    )

    class Config:
        """Pydantic config."""

        from_attributes = True


class UserCreate(BaseModel):
    """Credentials accepted when creating a user."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password_length(cls, value):
        return _validate_bcrypt_password_length(value)


class UserUpdate(BaseModel):
    """Credential changes accepted for an existing user."""

    email: Optional[EmailStr] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    role: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("password")
    @classmethod
    def validate_password_length(cls, value):
        return _validate_bcrypt_password_length(value)

    @field_validator("role")
    @classmethod
    def validate_role(cls, value):
        if value is not None and value not in VALID_USER_ROLES:
            raise ValueError(f"role must be one of {VALID_USER_ROLES}")
        return value


class ForgotPasswordRequest(BaseModel):
    """Email address requesting an account recovery link."""

    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Short-lived token and replacement credential submitted from a reset link."""

    token: str = Field(..., min_length=1, max_length=4096)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_length(cls, value):
        return _validate_bcrypt_password_length(value)


class ChangePasswordRequest(BaseModel):
    """Current and replacement credentials for an authenticated account."""

    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_length(cls, value):
        return _validate_bcrypt_password_length(value)


class PasswordMessage(BaseModel):
    """Generic password operation response."""

    message: str


class UserPublic(BaseModel):
    """Public credential record; password hashes are never serialized."""

    id: str
    email: str
    role: str = "user"
    is_active: bool = True


class ProfileCreate(BaseModel):
    """Profile details stored separately from credentials."""

    display_name: str = Field(..., min_length=1, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=40)
    address: Optional[str] = Field(default=None, max_length=250)


class ProfileUpdate(BaseModel):
    """Partial profile update."""

    display_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=40)
    address: Optional[str] = Field(default=None, max_length=250)


class ProfilePublic(ProfileCreate):
    """Profile response including its TinyDB user reference."""

    id: str
    user_uuid: str


class Token(BaseModel):
    """OAuth2 bearer-token response."""

    access_token: str
    token_type: str = "bearer"
