"""TinyDB database initialization and helpers."""

import os
from pathlib import Path
from tinydb import TinyDB
from datetime import datetime
from typing import Any, Dict, List, Optional

# Set up database path
DB_DIR = Path(__file__).parent / "data"
DB_DIR.mkdir(exist_ok=True)
DB_PATH = DB_DIR / "suppliers.json"


def get_db() -> TinyDB:
    """Get or create the TinyDB instance."""
    db = TinyDB(str(DB_PATH))
    return db


def init_db() -> TinyDB:
    """Initialize the database and return instance."""
    return get_db()


def close_db(db: TinyDB) -> None:
    """Close the database connection."""
    db.close()


def add_supplier(db: TinyDB, supplier_data: Dict[str, Any]) -> str:
    """Add a supplier to the database and return the doc ID."""
    # Add timestamp for first creation and update
    supplier_data["updated_at"] = datetime.now().isoformat()
    
    doc_id = db.insert(supplier_data)
    return str(doc_id)


def get_supplier(db: TinyDB, supplier_id: str) -> Optional[Dict[str, Any]]:
    """Get a supplier by ID."""
    try:
        doc_id = int(supplier_id)
        doc = db.get(doc_id=doc_id)
        if doc:
            return {**doc, "id": str(doc.doc_id)}
        return None
    except (ValueError, TypeError):
        return None


def get_all_suppliers(db: TinyDB) -> List[Dict[str, Any]]:
    """Get all suppliers from the database."""
    suppliers = db.all()
    return [{**doc, "id": str(doc.doc_id)} for doc in suppliers]


def filter_by_country(db: TinyDB, country: str) -> List[Dict[str, Any]]:
    """Filter suppliers by country."""
    suppliers = db.search(lambda doc: doc.get("country") == country)
    return [{**doc, "id": str(doc.doc_id)} for doc in suppliers]


def filter_by_category(db: TinyDB, category: str) -> List[Dict[str, Any]]:
    """Filter suppliers by product category."""
    suppliers = db.search(lambda doc: category in doc.get("categories", []))
    return [{**doc, "id": str(doc.doc_id)} for doc in suppliers]


def update_supplier(
    db: TinyDB, supplier_id: str, update_data: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """Update a supplier by ID."""
    try:
        doc_id = int(supplier_id)
        
        # Always update the timestamp when modifying
        update_data["updated_at"] = datetime.now().isoformat()
        
        db.update(update_data, doc_ids=[doc_id])
        doc = db.get(doc_id=doc_id)
        
        if doc:
            return {**doc, "id": str(doc.doc_id)}
        return None
    except (ValueError, TypeError):
        return None


def delete_supplier(db: TinyDB, supplier_id: str) -> bool:
    """Delete a supplier by ID."""
    try:
        doc_id = int(supplier_id)
        result = db.remove(doc_ids=[doc_id])
        return len(result) > 0
    except (ValueError, TypeError):
        return False
