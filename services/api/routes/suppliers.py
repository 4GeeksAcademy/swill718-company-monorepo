"""Supplier directory API endpoints."""

from fastapi import APIRouter, HTTPException, Query
from typing import List
from datetime import datetime
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import (
    init_db,
    close_db,
    add_supplier,
    get_supplier,
    get_all_suppliers,
    filter_by_country,
    filter_by_category,
    update_supplier,
    delete_supplier,
)
from models import Supplier, SupplierCreate, SupplierUpdate

router = APIRouter(prefix="/api/suppliers", tags=["suppliers"])


@router.on_event("shutdown")
def shutdown_event():
    """Close database connection on shutdown."""
    pass


@router.get("", response_model=List[Supplier])
def list_suppliers():
    """List all suppliers in the directory."""
    db = init_db()
    try:
        suppliers = get_all_suppliers(db)
        return [
            Supplier(
                id=s["id"],
                name=s["name"],
                country=s["country"],
                categories=s["categories"],
                rate_per_shipment=s["rate_per_shipment"],
                currency=s["currency"],
                status=s["status"],
                service_zone=s.get("service_zone"),
                contact_email=s.get("contact_email"),
                notes=s.get("notes"),
                updated_at=datetime.fromisoformat(s["updated_at"]),
            )
            for s in suppliers
        ]
    finally:
        close_db(db)


@router.get("/filter/country", response_model=List[Supplier])
def filter_suppliers_by_country(country: str = Query(..., description="Country: USA or Spain")):
    """Filter suppliers by country."""
    db = init_db()
    try:
        if country not in ["USA", "Spain"]:
            raise HTTPException(
                status_code=422,
                detail="Choose USA or Spain as the country."
            )
        suppliers = filter_by_country(db, country)
        return [
            Supplier(
                id=s["id"],
                name=s["name"],
                country=s["country"],
                categories=s["categories"],
                rate_per_shipment=s["rate_per_shipment"],
                currency=s["currency"],
                status=s["status"],
                service_zone=s.get("service_zone"),
                contact_email=s.get("contact_email"),
                notes=s.get("notes"),
                updated_at=datetime.fromisoformat(s["updated_at"]),
            )
            for s in suppliers
        ]
    finally:
        close_db(db)


@router.get("/filter/category", response_model=List[Supplier])
def filter_suppliers_by_category(category: str = Query(..., description="Product category")):
    """Filter suppliers by product category."""
    db = init_db()
    try:
        from models import VALID_CATEGORIES
        if category not in VALID_CATEGORIES:
            raise HTTPException(
                status_code=422,
                detail="Choose a supported supplier category."
            )
        suppliers = filter_by_category(db, category)
        return [
            Supplier(
                id=s["id"],
                name=s["name"],
                country=s["country"],
                categories=s["categories"],
                rate_per_shipment=s["rate_per_shipment"],
                currency=s["currency"],
                status=s["status"],
                service_zone=s.get("service_zone"),
                contact_email=s.get("contact_email"),
                notes=s.get("notes"),
                updated_at=datetime.fromisoformat(s["updated_at"]),
            )
            for s in suppliers
        ]
    finally:
        close_db(db)


@router.get("/{supplier_id}", response_model=Supplier)
def get_supplier_detail(supplier_id: str):
    """Get a specific supplier by ID."""
    db = init_db()
    try:
        supplier = get_supplier(db, supplier_id)
        if not supplier:
            raise HTTPException(status_code=404, detail="Supplier not found")
        return Supplier(
            id=supplier["id"],
            name=supplier["name"],
            country=supplier["country"],
            categories=supplier["categories"],
            rate_per_shipment=supplier["rate_per_shipment"],
            currency=supplier["currency"],
            status=supplier["status"],
            service_zone=supplier.get("service_zone"),
            contact_email=supplier.get("contact_email"),
            notes=supplier.get("notes"),
            updated_at=datetime.fromisoformat(supplier["updated_at"]),
        )
    finally:
        close_db(db)


@router.post("", response_model=Supplier, status_code=201)
def create_supplier(supplier_data: SupplierCreate):
    """Create a new supplier in the directory."""
    db = init_db()
    try:
        # Pydantic already validates the input, but we convert to dict
        supplier_dict = supplier_data.model_dump()
        supplier_id = add_supplier(db, supplier_dict)
        
        # Retrieve and return the created supplier
        supplier = get_supplier(db, supplier_id)
        return Supplier(
            id=supplier["id"],
            name=supplier["name"],
            country=supplier["country"],
            categories=supplier["categories"],
            rate_per_shipment=supplier["rate_per_shipment"],
            currency=supplier["currency"],
            status=supplier["status"],
            service_zone=supplier.get("service_zone"),
            contact_email=supplier.get("contact_email"),
            notes=supplier.get("notes"),
            updated_at=datetime.fromisoformat(supplier["updated_at"]),
        )
    finally:
        close_db(db)


@router.patch("/{supplier_id}", response_model=Supplier)
def update_supplier_detail(supplier_id: str, supplier_data: SupplierUpdate):
    """Update a supplier's details. The updated_at timestamp is automatically recorded."""
    db = init_db()
    try:
        # Check if supplier exists
        existing = get_supplier(db, supplier_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Supplier not found")
        
        # Filter out None values
        update_dict = {k: v for k, v in supplier_data.model_dump().items() if v is not None}
        
        if not update_dict:
            # If no fields to update, return existing supplier
            return Supplier(
                id=existing["id"],
                name=existing["name"],
                country=existing["country"],
                categories=existing["categories"],
                rate_per_shipment=existing["rate_per_shipment"],
                currency=existing["currency"],
                status=existing["status"],
                service_zone=existing.get("service_zone"),
                contact_email=existing.get("contact_email"),
                notes=existing.get("notes"),
                updated_at=datetime.fromisoformat(existing["updated_at"]),
            )
        
        # Validate the full supplier object after update
        # Merge existing with updates
        merged = {**existing, **update_dict}
        # Remove system fields before validation
        merged_for_validation = {k: v for k, v in merged.items() if k not in ["id", "updated_at"]}
        
        from models import SupplierBase
        try:
            SupplierBase(**merged_for_validation)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Supplier details are invalid. Please review the submitted fields.") from exc
        
        # Update in database
        updated = update_supplier(db, supplier_id, update_dict)
        if not updated:
            raise HTTPException(status_code=404, detail="Supplier not found")
        
        return Supplier(
            id=updated["id"],
            name=updated["name"],
            country=updated["country"],
            categories=updated["categories"],
            rate_per_shipment=updated["rate_per_shipment"],
            currency=updated["currency"],
            status=updated["status"],
            service_zone=updated.get("service_zone"),
            contact_email=updated.get("contact_email"),
            notes=updated.get("notes"),
            updated_at=datetime.fromisoformat(updated["updated_at"]),
        )
    finally:
        close_db(db)


@router.delete("/{supplier_id}", status_code=204)
def delete_supplier_detail(supplier_id: str):
    """Delete a supplier from the directory."""
    db = init_db()
    try:
        success = delete_supplier(db, supplier_id)
        if not success:
            raise HTTPException(status_code=404, detail="Supplier not found")
    finally:
        close_db(db)
