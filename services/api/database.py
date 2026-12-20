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
INCIDENTS_DB_PATH = DB_DIR / "incidents.json"


def _incidents_db() -> TinyDB:
    """Open the operational incidents store, isolated from supplier data."""
    return TinyDB(str(INCIDENTS_DB_PATH))


def list_incidents() -> List[Dict[str, Any]]:
    db = _incidents_db()
    try:
        table = db.table("incidents")
        return [{**doc, "id": str(doc.doc_id)} for doc in table.all()]
    finally:
        db.close()


def get_incident(incident_id: str) -> Optional[Dict[str, Any]]:
    try:
        db = _incidents_db()
        try:
            doc = db.table("incidents").get(doc_id=int(incident_id))
            return {**doc, "id": str(doc.doc_id)} if doc else None
        finally:
            db.close()
    except (ValueError, TypeError):
        return None


def create_incident(incident_data: Dict[str, Any]) -> Dict[str, Any]:
    db = _incidents_db()
    try:
        table = db.table("incidents")
        doc_id = table.insert(incident_data)
        return {**table.get(doc_id=doc_id), "id": str(doc_id)}
    finally:
        db.close()


def update_incident(incident_id: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        db = _incidents_db()
        try:
            table = db.table("incidents")
            doc_id = int(incident_id)
            if not table.get(doc_id=doc_id):
                return None
            table.update(update_data, doc_ids=[doc_id])
            doc = table.get(doc_id=doc_id)
            return {**doc, "id": str(doc_id)} if doc else None
        finally:
            db.close()
    except (ValueError, TypeError):
        return None


def seed_incidents(incidents: List[Dict[str, Any]]) -> int:
    """Insert historical incidents once, keyed by original incident_id."""
    db = _incidents_db()
    inserted = 0
    try:
        table = db.table("incidents")
        known = {doc.get("historical_id") for doc in table.all() if doc.get("historical_id")}
        for incident in incidents:
            historical_id = incident.get("historical_id")
            if historical_id and historical_id in known:
                continue
            table.insert(incident)
            if historical_id:
                known.add(historical_id)
            inserted += 1
        return inserted
    finally:
        db.close()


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


def create_password_reset_token(user_id: str, token_hash: str, expires_at: str) -> None:
    """Persist a hashed, one-use password reset token."""
    db = _auth_db()
    try:
        db.table("password_reset_tokens").insert({
            "user_id": user_id,
            "token_hash": token_hash,
            "expires_at": expires_at,
        })
    finally:
        db.close()


def discard_password_reset_token(token_hash: str) -> None:
    """Remove a reset token that was not successfully delivered."""
    db = _auth_db()
    try:
        db.table("password_reset_tokens").remove(
            lambda token: token.get("token_hash") == token_hash
        )
    finally:
        db.close()


def consume_password_reset_token(token_hash: str, hashed_password: str) -> bool:
    """Replace a user's password and consume the supplied reset token."""
    db = _auth_db()
    try:
        users = db.table("users")
        tokens = db.table("password_reset_tokens")
        reset = tokens.get(lambda token: token.get("token_hash") == token_hash)
        if not reset:
            return False
        try:
            expires_at = datetime.fromisoformat(reset["expires_at"])
        except (KeyError, TypeError, ValueError):
            tokens.remove(doc_ids=[reset.doc_id])
            return False
        if expires_at <= datetime.now().astimezone():
            tokens.remove(doc_ids=[reset.doc_id])
            return False
        try:
            user_id = int(reset["user_id"])
        except (KeyError, TypeError, ValueError):
            tokens.remove(doc_ids=[reset.doc_id])
            return False
        user = users.get(doc_id=user_id)
        if not user or not user.get("is_active", True):
            tokens.remove(doc_ids=[reset.doc_id])
            return False
        users.update({"hashed_password": hashed_password}, doc_ids=[user_id])
        tokens.remove(lambda token: token.get("user_id") == str(user_id))
        return True
    finally:
        db.close()


def invalidate_password_reset_tokens(user_id: str) -> None:
    """Invalidate all outstanding reset links belonging to a user."""
    db = _auth_db()
    try:
        db.table("password_reset_tokens").remove(
            lambda token: token.get("user_id") == user_id
        )
    finally:
        db.close()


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
