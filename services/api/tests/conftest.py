"""Shared fixtures for authentication tests.

Every test gets an isolated TinyDB database in a temporary directory and a
known JWT_SECRET_KEY so that tokens can be inspected and forged deterministically.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from jose import jwt as jose_jwt

# --- Patch environment BEFORE any application code reads it ---
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")

from main import app
import database
import auth_security
from auth_security import hash_password, create_access_token
from database import create_user, get_user_by_id


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _isolated_db() -> Generator[None, None, None]:
    """Replace every TinyDB path with a temporary file for the duration of each test.

    Patching ``database.AUTH_DB_PATH``, ``database.DB_PATH``, and
    ``database.INCIDENTS_DB_PATH`` ensures that no test can accidentally read or
    corrupt the development database.
    """
    tmp = tempfile.TemporaryDirectory(prefix="trackflow-auth-test-")
    try:
        auth_db = Path(tmp.name) / "auth.json"
        supplier_db = Path(tmp.name) / "suppliers.json"
        incidents_db = Path(tmp.name) / "incidents.json"
        with (
            patch.object(database, "AUTH_DB_PATH", auth_db),
            patch.object(database, "DB_PATH", supplier_db),
            patch.object(database, "INCIDENTS_DB_PATH", incidents_db),
        ):
            yield
    finally:
        tmp.cleanup()


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """Return a TestClient that shares the patched database paths."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def secret_key() -> str:
    """The JWT secret key used during tests."""
    return "test-only-secret"


# ---------------------------------------------------------------------------
# Helper factories
# ---------------------------------------------------------------------------

@pytest.fixture
def given_user() -> dict[str, Any]:
    """Create and return an active user with a known password."""
    return create_user(
        "test-user@example.com",
        hash_password("correct-horse-battery-staple"),
        role="user",
        is_active=True,
    )


@pytest.fixture
def given_admin_user() -> dict[str, Any]:
    """Create and return an active admin user."""
    return create_user(
        "admin@example.com",
        hash_password("admin-secret-123"),
        role="admin",
        is_active=True,
    )


@pytest.fixture
def given_inactive_user() -> dict[str, Any]:
    """Create and return a deactivated user."""
    return create_user(
        "inactive@example.com",
        hash_password("inactive-secret"),
        role="user",
        is_active=False,
    )


@pytest.fixture
def auth_header(given_user) -> dict[str, str]:
    """Return an Authorization header for *given_user*."""
    token = create_access_token(given_user["id"])
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_auth_header(given_admin_user) -> dict[str, str]:
    """Return an Authorization header for *given_admin_user*."""
    token = create_access_token(given_admin_user["id"])
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Token helpers used inside test bodies
# ---------------------------------------------------------------------------

def build_expired_token(subject: str, secret: str = "test-only-secret") -> str:
    """Build a JWT whose ``exp`` is in the past (Unix epoch 1)."""
    return jose_jwt.encode(
        {"sub": subject, "exp": 1},
        secret,
        algorithm="HS256",
    )


def build_token_with_missing_sub(secret: str = "test-only-secret") -> str:
    """Build a structurally valid JWT that has no ``sub`` claim."""
    return jose_jwt.encode(
        {"exp": 99_999_999_999},
        secret,
        algorithm="HS256",
    )


def build_token_with_bad_signature(secret: str = "test-only-secret") -> str:
    """Build a JWT signed with a *different* key (wrong secret)."""
    return jose_jwt.encode(
        {"sub": "1", "exp": 99_999_999_999},
        secret + "-different",
        algorithm="HS256",
    )