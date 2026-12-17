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
AUTH_DB_PATH = DB_DIR / "auth.json"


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


def _auth_db():
    """Open the TinyDB database containing users and profiles."""
    return TinyDB(str(AUTH_DB_PATH))


def _auth_doc(doc: Any) -> Dict[str, Any]:
    return {**doc, "id": str(doc.doc_id)}


def create_user(
    email: str, hashed_password: str, role: str = "user", is_active: bool = True
) -> Dict[str, Any]:
    """Create a credential-only user in the auth TinyDB file."""
    db = _auth_db()
    table = db.table("users")
    try:
        if table.get(lambda user: user.get("email", "").casefold() == email.casefold()):
            raise ValueError("A user with this email already exists")
        user_id = table.insert({
            "email": email,
            "hashed_password": hashed_password,
            "role": role,
            "is_active": is_active,
        })
        return _auth_doc(table.get(doc_id=user_id))
    finally:
        db.close()


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    db = _auth_db()
    table = db.table("users")
    try:
        user = table.get(lambda record: record.get("email", "").casefold() == email.casefold())
        return _auth_doc(user) if user else None
    finally:
        db.close()


def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    try:
        db = _auth_db()
        try:
            user = db.table("users").get(doc_id=int(user_id))
            return _auth_doc(user) if user else None
        finally:
            db.close()
    except (ValueError, TypeError):
        return None


def list_users() -> List[Dict[str, Any]]:
    db = _auth_db()
    table = db.table("users")
    try:
        return [_auth_doc(user) for user in table.all()]
    finally:
        db.close()


def update_user(user_id: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        db = _auth_db()
        table = db.table("users")
        try:
            doc_id = int(user_id)
            existing = table.get(doc_id=doc_id)
            if not existing:
                return None
            if "email" in update_data:
                duplicate = table.get(
                    lambda user: user.get("email", "").casefold() == update_data["email"].casefold()
                    and str(user.doc_id) != user_id
                )
                if duplicate:
                    raise ValueError("A user with this email already exists")
            table.update(update_data, doc_ids=[doc_id])
            return _auth_doc(table.get(doc_id=doc_id))
        finally:
            db.close()
    except (ValueError, TypeError) as exc:
        if str(exc) == "A user with this email already exists":
            raise
        return None


def delete_user(user_id: str) -> bool:
    try:
        db = _auth_db()
        users = db.table("users")
        profiles = db.table("profiles")
        try:
            doc_id = int(user_id)
            if not users.get(doc_id=doc_id):
                return False
            users.remove(doc_ids=[doc_id])
            profiles.remove(lambda profile: profile.get("user_uuid") == user_id)
            return True
        finally:
            db.close()
    except (ValueError, TypeError):
        return False


def get_profile_by_user_id(user_id: str) -> Optional[Dict[str, Any]]:
    db = _auth_db()
    table = db.table("profiles")
    try:
        profile = table.get(lambda record: record.get("user_uuid") == user_id)
        return _auth_doc(profile) if profile else None
    finally:
        db.close()


def create_profile(user_id: str, profile_data: Dict[str, Any]) -> Dict[str, Any]:
    db = _auth_db()
    table = db.table("profiles")
    try:
        existing = table.get(lambda profile: profile.get("user_uuid") == user_id)
        if existing:
            raise ValueError("A profile already exists for this user")
        profile_id = table.insert({**profile_data, "user_uuid": user_id})
        return _auth_doc(table.get(doc_id=profile_id))
    finally:
        db.close()


def update_profile(user_id: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = _auth_db()
    table = db.table("profiles")
    try:
        profile = table.get(lambda record: record.get("user_uuid") == user_id)
        if not profile:
            return None
        table.update(update_data, doc_ids=[profile.doc_id])
        return _auth_doc(table.get(doc_id=profile.doc_id))
    finally:
        db.close()


def delete_profile(user_id: str) -> bool:
    db = _auth_db()
    table = db.table("profiles")
    try:
        profile = table.get(lambda record: record.get("user_uuid") == user_id)
        if not profile:
            return False
        table.remove(doc_ids=[profile.doc_id])
        return True
    finally:
        db.close()
