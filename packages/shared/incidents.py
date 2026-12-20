"""Incident domain validation shared by the API and CSV seed command."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


IncidentOrigin = Literal["customer", "branch", "internal"]
IncidentStatus = Literal["open", "in_progress", "resolved", "discarded"]
IncidentBranch = Literal["central", "la_warehouse", "la_office", "zaragoza_warehouse", "zaragoza_office"]
IncidentCategory = Literal[
    "lost_parcel",
    "delivery_failure",
    "inventory_discrepancy",
    "carrier_issue",
    "returns_issue",
    "warehouse_incident",
    "system_failure",
    "client_complaint",
    "other",
]


BRANCH_LABELS: dict[IncidentBranch, str] = {
    "central": "Central",
    "la_warehouse": "Los Angeles — Warehouse",
    "la_office": "Los Angeles — Office",
    "zaragoza_warehouse": "Zaragoza — Warehouse",
    "zaragoza_office": "Zaragoza — Office",
}

CATEGORY_LABELS: dict[IncidentCategory, str] = {
    "lost_parcel": "Lost parcel",
    "delivery_failure": "Delivery failure",
    "inventory_discrepancy": "Inventory discrepancy",
    "carrier_issue": "Carrier issue",
    "returns_issue": "Returns issue",
    "warehouse_incident": "Warehouse incident",
    "system_failure": "System failure",
    "client_complaint": "Client complaint",
    "other": "Other",
}


class IncidentInput(BaseModel):
    """Fields required to register an incident through the browser/API."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=10, max_length=5000)
    origin: IncidentOrigin
    reporter: str = Field(min_length=2, max_length=120)
    branch: IncidentBranch
    category: IncidentCategory
    customer_email: str | None = Field(default=None, max_length=254)
    tracking_number: str | None = Field(default=None, max_length=100)

    @field_validator("customer_email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value and ("@" not in value or "." not in value.rsplit("@", 1)[-1]):
            raise ValueError("Enter a valid email address")
        return value or None


class IncidentRecord(IncidentInput):
    """Persisted incident, including lifecycle and audit fields."""

    id: str
    status: IncidentStatus = "open"
    created_at: datetime
    updated_at: datetime
    source: Literal["browser", "historical_csv"] = "browser"
    historical_id: str | None = None
    reported_by_user_id: str | None = None
    updated_by_user_id: str | None = None


class IncidentStatusUpdate(BaseModel):
    status: IncidentStatus


class IncidentList(BaseModel):
    items: list[IncidentRecord]
    total: int


class IncidentSummary(BaseModel):
    total: int
    open: int
    in_progress: int
    resolved: int
    discarded: int
    by_origin: dict[str, int]
    by_branch: dict[str, int]
    by_category: dict[str, int]