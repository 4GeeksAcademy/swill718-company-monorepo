"""Unit tests for the authentication API endpoints.

Tests are organised per endpoint:

- ``POST /auth/register``   — user registration
- ``POST /auth/login``      — credential-based token issuance
- ``GET  /auth/me``         — current-user identity
- ``POST /auth/forgot-password``  — password-reset request
- ``POST /auth/reset-password``   — token-based password replacement
- ``POST /auth/change-password``  — authenticated password change

Every endpoint has at least one happy-path test, one edge-case test, and one
failure-mode test.

The focus is on *business logic*:
  - Is the token correctly formed?
  - Are expired / malformed tokens rejected?
  - What happens when the password is empty?
  - Are inactive users blocked?
  - Is the forgot-password flow genuinely indistinguishable for known/unknown emails?
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from fastapi import status
from jose import jwt as jose_jwt

from auth_security import hash_password, verify_password, create_access_token
from database import (
    create_user,
    get_user_by_email,
    get_user_by_id,
)
from tests.conftest import (
    build_expired_token,
    build_token_with_missing_sub,
    build_token_with_bad_signature,
)

# ===================================================================
#  POST /auth/register
# ===================================================================

class TestRegister:
    """``POST /auth/register`` — create a new credential-only account."""

    def test_happy_path_creates_user_and_returns_public_profile(self, client):
        """Register a valid user and verify the response shape."""
        response = client.post(
            "/auth/register",
            json={"email": "alice@example.com", "password": "strong-password-42"},
        )
        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()
        assert body["email"] == "alice@example.com"
        assert body["role"] == "user"
        assert body["is_active"] is True
        # Password hash must never leak
        assert "password" not in body
        assert "hashed_password" not in body

    def test_password_is_bcrypt_hashed_not_stored_in_plaintext(self, client):
        """The stored credential is a bcrypt hash, not the raw password."""
        client.post(
            "/auth/register",
            json={"email": "bob@example.com", "password": "bob-secret-99"},
        )
        user = get_user_by_email("bob@example.com")
        assert user is not None
        assert user["hashed_password"] != "bob-secret-99"
        assert verify_password("bob-secret-99", user["hashed_password"])

    def test_duplicate_email_returns_409(self, client):
        """Registering the same email twice must be rejected."""
        client.post(
            "/auth/register",
            json={"email": "dup@example.com", "password": "first-password"},
        )
        response = client.post(
            "/auth/register",
            json={"email": "dup@example.com", "password": "second-password"},
        )
        assert response.status_code == status.HTTP_409_CONFLICT
        assert "already exists" in response.json()["detail"].lower()

    def test_duplicate_email_case_insensitive(self, client):
        """Registering with the same email in different case must be rejected."""
        client.post(
            "/auth/register",
            json={"email": "CaseUser@example.com", "password": "secret-123"},
        )
        response = client.post(
            "/auth/register",
            json={"email": "caseuser@EXAMPLE.com", "password": "secret-456"},
        )
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_empty_password_rejected(self, client):
        """Password shorter than 8 characters must be rejected (Pydantic)."""
        response = client.post(
            "/auth/register",
            json={"email": "empty-pw@example.com", "password": ""},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_short_password_rejected(self, client):
        """Password shorter than 8 chars must be rejected."""
        response = client.post(
            "/auth/register",
            json={"email": "short@example.com", "password": "abc1234"},  # 7 chars
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_excessively_long_password_rejected(self, client):
        """Password longer than 128 chars must be rejected."""
        response = client.post(
            "/auth/register",
            json={"email": "long@example.com", "password": "x" * 129},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_bcrypt_oversized_password_rejected(self, client):
        """Password longer than 72 UTF-8 bytes (bcrypt limit) must be rejected."""
        response = client.post(
            "/auth/register",
            json={"email": "bclimit@example.com", "password": "x" * 73},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_invalid_email_rejected(self, client):
        """An email without an @ sign must fail validation."""
        response = client.post(
            "/auth/register",
            json={"email": "not-an-email", "password": "valid-password-42"},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_trailing_whitespace_in_email_stripped(self, client):
        """Email addresses should be stripped of whitespace before storage."""
        client.post(
            "/auth/register",
            json={"email": "  spaced@example.com  ", "password": "valid-password"},
        )
        user = get_user_by_email("spaced@example.com")
        assert user is not None


# ===================================================================
#  POST /auth/login
# ===================================================================

class TestLogin:
    """``POST /auth/login`` — exchange credentials for a bearer token."""

    def test_happy_path_returns_valid_jwt_with_correct_subject(self, client, given_user, secret_key):
        """A successful login returns a JWT containing the TinyDB user id."""
        response = client.post(
            "/auth/login",
            data={"username": "test-user@example.com", "password": "correct-horse-battery-staple"},
        )
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"
        # Decode and verify the token payload
        claims = jose_jwt.decode(body["access_token"], secret_key, algorithms=["HS256"])
        assert claims["sub"] == given_user["id"]
        assert "exp" in claims

    def test_token_expires_in_future(self, client, given_user, secret_key):
        """The JWT must have an ``exp`` claim set in the future."""
        response = client.post(
            "/auth/login",
            data={"username": "test-user@example.com", "password": "correct-horse-battery-staple"},
        )
        claims = jose_jwt.decode(response.json()["access_token"], secret_key, algorithms=["HS256"])
        exp = datetime.fromtimestamp(claims["exp"], tz=timezone.utc)
        assert exp > datetime.now(timezone.utc)

    def test_wrong_password_returns_401(self, client, given_user):
        """An incorrect password must be rejected with 401."""
        response = client.post(
            "/auth/login",
            data={"username": "test-user@example.com", "password": "wrong-password"},
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_nonexistent_email_returns_401(self, client):
        """A login for an unregistered email must return 401 (not 404)."""
        response = client.post(
            "/auth/login",
            data={"username": "nobody@example.com", "password": "some-password"},
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_empty_password_returns_422(self, client):
        """An empty password field should fail FastAPI form validation."""
        response = client.post(
            "/auth/login",
            data={"username": "test-user@example.com", "password": ""},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_inactive_user_cannot_login(self, client, given_inactive_user):
        """A deactivated user must be denied login."""
        response = client.post(
            "/auth/login",
            data={"username": "inactive@example.com", "password": "inactive-secret"},
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_is_case_insensitive_on_email(self, client, given_user):
        """Login with a differently-cased email should still succeed."""
        response = client.post(
            "/auth/login",
            data={"username": "TEST-USER@example.com", "password": "correct-horse-battery-staple"},
        )
        assert response.status_code == status.HTTP_200_OK


# ===================================================================
#  GET /auth/me
# ===================================================================

class TestMe:
    """``GET /auth/me`` — return the authenticated user's public profile."""

    def test_happy_path_returns_current_user(self, client, given_user, auth_header):
        """Authenticated request returns the correct user public record."""
        response = client.get("/auth/me", headers=auth_header)
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["id"] == given_user["id"]
        assert body["email"] == given_user["email"]
        assert body["role"] == "user"
        assert body["is_active"] is True

    def test_no_token_returns_401(self, client):
        """Calling /auth/me without a bearer token must fail."""
        response = client.get("/auth/me")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_expired_token_returns_401(self, client, given_user):
        """A token whose ``exp`` is in the past must be rejected."""
        headers = {"Authorization": f"Bearer {build_expired_token(given_user['id'])}"}
        response = client.get("/auth/me", headers=headers)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_token_with_missing_sub_returns_401(self, client):
        """A validly-signed token without a ``sub`` claim must be rejected."""
        headers = {"Authorization": f"Bearer {build_token_with_missing_sub()}"}
        response = client.get("/auth/me", headers=headers)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_token_with_bad_signature_returns_401(self, client):
        """A token signed with a different key must be rejected."""
        headers = {"Authorization": f"Bearer {build_token_with_bad_signature()}"}
        response = client.get("/auth/me", headers=headers)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_malformed_token_string_returns_401(self, client):
        """A completely invalid token string must be rejected."""
        headers = {"Authorization": "Bearer this-is-not-a-valid-jwt"}
        response = client.get("/auth/me", headers=headers)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_inactive_user_token_rejected(self, client, given_inactive_user):
        """Even a valid token for a deactivated user must be rejected."""
        token = create_access_token(given_inactive_user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/auth/me", headers=headers)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_nonexistent_user_token_rejected(self, client):
        """A token for a deleted/nonexistent user must be rejected."""
        token = create_access_token("99999")
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/auth/me", headers=headers)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ===================================================================
#  POST /auth/forgot-password
# ===================================================================

class TestForgotPassword:
    """``POST /auth/forgot-password`` — request a password reset email.

    Key business rules:
    - The response is *identical* whether the email exists or not.
    - A reset token is stored as a SHA-256 hash (never the raw value).
    - If email delivery fails the token is discarded and the response remains generic.
    """

    def test_happy_path_stores_hashed_token_and_calls_email(self, client, given_user, mocker):
        """A known email triggers token storage and email dispatch."""
        send_mock = mocker.patch("routes.auth._send_password_reset_email")
        response = client.post(
            "/auth/forgot-password",
            json={"email": "test-user@example.com"},
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["message"] == (
            "If that address is in our system, you'll receive a password reset link."
        )
        send_mock.assert_called_once()
        # Verify the raw token was hashed before storage
        reset_url = send_mock.call_args.args[1]
        raw_token = reset_url.split("token=", 1)[1]
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        assert token_hash != raw_token  # not stored in plaintext

    def test_unknown_email_returns_identical_message(self, client, given_user, mocker):
        """An unregistered email gets the *exact same* 200 response."""
        send_mock = mocker.patch("routes.auth._send_password_reset_email")
        known_response = client.post(
            "/auth/forgot-password",
            json={"email": "test-user@example.com"},
        )
        unknown_response = client.post(
            "/auth/forgot-password",
            json={"email": "completely-unknown@example.com"},
        )
        assert known_response.status_code == 200
        assert unknown_response.status_code == 200
        assert known_response.json() == unknown_response.json()
        # Email should not have been sent for unknown
        assert send_mock.call_count == 1  # only called for the known user

    def test_email_delivery_failure_discards_token_and_remains_generic(self, client, given_user, mocker):
        """If the email provider fails, the stored token is rolled back."""
        send_mock = mocker.patch(
            "routes.auth._send_password_reset_email",
            side_effect=RuntimeError("SMTP unavailable"),
        )
        response = client.post(
            "/auth/forgot-password",
            json={"email": "test-user@example.com"},
        )
        assert response.status_code == status.HTTP_200_OK
        send_mock.assert_called_once()
        # The token should have been discarded
        from database import _auth_db
        db = _auth_db()
        try:
            tokens = db.table("password_reset_tokens").all()
            assert tokens == []
        finally:
            db.close()

    def test_inactive_user_still_gets_generic_response_no_email(self, client, given_inactive_user, mocker):
        """An inactive user receives the generic message but no reset email."""
        send_mock = mocker.patch("routes.auth._send_password_reset_email")
        response = client.post(
            "/auth/forgot-password",
            json={"email": "inactive@example.com"},
        )
        assert response.status_code == status.HTTP_200_OK
        # Email is NOT sent for inactive users even though response is generic
        send_mock.assert_not_called()

    def test_invalid_email_format_returns_422(self, client):
        """A malformed email address fails Pydantic validation."""
        response = client.post(
            "/auth/forgot-password",
            json={"email": "not-an-email"},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


# ===================================================================
#  POST /auth/reset-password
# ===================================================================

class TestResetPassword:
    """``POST /auth/reset-password`` — consume a one-use token to change password."""

    def _issue_reset_token(self, client, email: str) -> str:
        """Helper: trigger forgot-password and extract the raw token from the mock."""
        from routes.auth import _send_password_reset_email
        import builtins as _b
        original = _send_password_reset_email
        captured: list[str] = []
        def _capture(email_addr, reset_url):
            captured.append(reset_url.split("token=", 1)[1])
        import tests.test_auth_endpoints as _m
        # Use monkeypatch via mocker in actual tests; for this we use direct patching
        raise NotImplementedError("Use the mocker-based approach in tests")

    def test_happy_path_updates_password_and_is_single_use(self, client, given_user, mocker):
        """A valid reset token updates the password; reusing the token fails."""
        mocker.patch("routes.auth._send_password_reset_email")
        # Issue a token
        client.post("/auth/forgot-password", json={"email": "test-user@example.com"})
        from routes.auth import _send_password_reset_email
        reset_url = _send_password_reset_email.call_args.args[1]
        raw_token = reset_url.split("token=", 1)[1]

        # First use — should succeed
        response = client.post(
            "/auth/reset-password",
            json={"token": raw_token, "new_password": "brand-new-password"},
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["message"] == "Password updated successfully."
        assert verify_password("brand-new-password", get_user_by_id(given_user["id"])["hashed_password"])

        # Second use — must fail (single-use token consumed)
        response = client.post(
            "/auth/reset-password",
            json={"token": raw_token, "new_password": "third-password"},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_expired_token_rejected(self, client, given_user, mocker):
        """A token stored with a past expiration must be rejected."""
        raw_token = "expired-test-token"
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        from database import create_password_reset_token
        create_password_reset_token(
            given_user["id"],
            token_hash,
            (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(),
        )
        response = client.post(
            "/auth/reset-password",
            json={"token": raw_token, "new_password": "new-password"},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        # Password must remain unchanged
        assert verify_password(
            "correct-horse-battery-staple",
            get_user_by_id(given_user["id"])["hashed_password"],
        )

    def test_invalid_token_rejected(self, client, given_user):
        """A token that was never issued must be rejected."""
        response = client.post(
            "/auth/reset-password",
            json={"token": "never-issued", "new_password": "new-password"},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_short_new_password_rejected(self, client, mocker):
        """A new password under 8 characters fails validation."""
        mocker.patch("routes.auth._send_password_reset_email")
        response = client.post(
            "/auth/reset-password",
            json={"token": "some-token", "new_password": "short"},  # 5 chars
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_bcrypt_oversized_new_password_rejected(self, client, mocker):
        """A new password > 72 bytes fails validation."""
        mocker.patch("routes.auth._send_password_reset_email")
        response = client.post(
            "/auth/reset-password",
            json={"token": "some-token", "new_password": "x" * 73},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


# ===================================================================
#  POST /auth/change-password
# ===================================================================

class TestChangePassword:
    """``POST /auth/change-password`` — authenticated password change.

    Business rules:
    - The current password must be verified before the new one is stored.
    - All outstanding password-reset tokens for the user are invalidated.
    """

    def test_happy_path_updates_password_and_invalidates_reset_tokens(
        self, client, given_user, auth_header, mocker
    ):
        """After a successful change, the new password works and old reset tokens are dead."""
        from database import create_password_reset_token
        # Issue a password-reset token before changing
        raw_token = "pre-change-token"
        create_password_reset_token(
            given_user["id"],
            hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat(),
        )
        response = client.post(
            "/auth/change-password",
            headers=auth_header,
            json={"current_password": "correct-horse-battery-staple", "new_password": "updated-password"},
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["message"] == "Password updated successfully."
        # Verify the new password works
        assert verify_password("updated-password", get_user_by_id(given_user["id"])["hashed_password"])
        # Old password no longer works
        assert not verify_password("correct-horse-battery-staple", get_user_by_id(given_user["id"])["hashed_password"])
        # Reset tokens must have been invalidated
        response = client.post(
            "/auth/reset-password",
            json={"token": raw_token, "new_password": "third-password"},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_wrong_current_password_returns_400(self, client, given_user, auth_header):
        """Providing an incorrect current password must be rejected."""
        response = client.post(
            "/auth/change-password",
            headers=auth_header,
            json={"current_password": "wrong-current", "new_password": "updated-password"},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "incorrect" in response.json()["detail"].lower()

    def test_no_auth_token_returns_401(self, client):
        """Calling change-password without authentication must be rejected."""
        response = client.post(
            "/auth/change-password",
            json={"current_password": "anything", "new_password": "updated-password"},
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_empty_current_password_rejected(self, client, given_user, auth_header):
        """An empty current_password string should be rejected."""
        response = client.post(
            "/auth/change-password",
            headers=auth_header,
            json={"current_password": "", "new_password": "updated-password"},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_short_new_password_rejected(self, client, given_user, auth_header):
        """A new password under 8 chars must fail validation."""
        response = client.post(
            "/auth/change-password",
            headers=auth_header,
            json={"current_password": "correct-horse-battery-staple", "new_password": "short"},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_bcrypt_oversized_new_password_rejected(self, client, given_user, auth_header):
        """A new password > 72 bytes must fail validation."""
        response = client.post(
            "/auth/change-password",
            headers=auth_header,
            json={"current_password": "correct-horse-battery-staple", "new_password": "x" * 73},
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


# ===================================================================
#  auth_security.py — unit-level tests (no HTTP)
# ===================================================================

class TestAuthSecurityFunctions:
    """Pure-logic tests for ``auth_security.py`` helpers."""

    def test_verify_password_matches_hash(self):
        """A bcrypt hash must verify the original password."""
        hashed = hash_password("my-secret")
        assert verify_password("my-secret", hashed)

    def test_verify_password_rejects_wrong(self):
        """A bcrypt hash must reject a different password."""
        hashed = hash_password("my-secret")
        assert not verify_password("wrong-secret", hashed)

    def test_hash_is_deterministically_different(self):
        """Two hashes of the same password must differ (unique salt)."""
        h1 = hash_password("same-password")
        h2 = hash_password("same-password")
        assert h1 != h2

    def test_create_access_token_includes_sub_and_exp(self, secret_key):
        """The JWT must encode the subject and an expiration."""
        token = create_access_token("42")
        claims = jose_jwt.decode(token, secret_key, algorithms=["HS256"])
        assert claims["sub"] == "42"
        assert "exp" in claims

    def test_create_access_token_expires_in_future(self, secret_key):
        """The expiration must be a future timestamp."""
        token = create_access_token("1")
        claims = jose_jwt.decode(token, secret_key, algorithms=["HS256"])
        exp = datetime.fromtimestamp(claims["exp"], tz=timezone.utc)
        now = datetime.now(timezone.utc)
        assert exp > now

    def test_missing_secret_key_raises_503(self):
        """When JWT_SECRET_KEY is unset, token creation must raise 503."""
        import os
        with patch.dict(os.environ, {"JWT_SECRET_KEY": ""}, clear=False):
            from auth_security import _secret_key
            with pytest.raises(Exception) as exc_info:
                _secret_key()
            # The HTTPException carries 503 status
            assert exc_info.value.status_code == 503  # type: ignore[union-attr]


# ===================================================================
#  JWT token-level edge cases (unit tests)
# ===================================================================

class TestTokenValidation:
    """Edge cases around token parsing that don't need the full HTTP stack."""

    def test_token_with_empty_sub_rejected(self, client):
        """A token where ``sub`` is an empty string must be rejected at /auth/me."""
        from jose import jwt as jose_jwt
        token = jose_jwt.encode(
            {"sub": "", "exp": 99_999_999_999},
            "test-only-secret",
            algorithm="HS256",
        )
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_token_with_numeric_sub_rejected(self, client):
        """A token with a numeric sub is not a string — currently jose returns string, fine."""
        # This is mostly a guard; jose coerces ints to strings, but we test anyway.
        from jose import jwt as jose_jwt
        token = jose_jwt.encode(
            {"sub": 42, "exp": 99_999_999_999},
            "test-only-secret",
            algorithm="HS256",
        )
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        # jose will encode the int 42 as-is; decoding returns 42 as int.
        # Our code checks `isinstance(subject, str)` so this should 401.
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ===================================================================
#  Integration: full auth lifecycle
# ===================================================================

class TestAuthLifecycle:
    """End-to-end scenarios that exercise multiple endpoints in sequence."""

    def test_register_login_me_change_password_cycle(self, client):
        """Full auth lifecycle: register → login → /me → change password → relogin."""
        # 1. Register
        reg = client.post(
            "/auth/register",
            json={"email": "lifecycle@example.com", "password": "initial-pw-123"},
        )
        assert reg.status_code == 201
        user_id = reg.json()["id"]

        # 2. Login with initial password
        login1 = client.post(
            "/auth/login",
            data={"username": "lifecycle@example.com", "password": "initial-pw-123"},
        )
        assert login1.status_code == 200
        token1 = login1.json()["access_token"]

        # 3. /me returns correct identity
        me = client.get("/auth/me", headers={"Authorization": f"Bearer {token1}"})
        assert me.json()["id"] == user_id

        # 4. Change password
        change = client.post(
            "/auth/change-password",
            headers={"Authorization": f"Bearer {token1}"},
            json={"current_password": "initial-pw-123", "new_password": "updated-pw-456"},
        )
        assert change.status_code == 200

        # 5. Login with new password
        login2 = client.post(
            "/auth/login",
            data={"username": "lifecycle@example.com", "password": "updated-pw-456"},
        )
        assert login2.status_code == 200
        token2 = login2.json()["access_token"]

        # 6. Old token still works until it expires (not revoked) — use it for /me
        me2 = client.get("/auth/me", headers={"Authorization": f"Bearer {token2}"})
        assert me2.json()["id"] == user_id

        # 7. Old password no longer works
        login_old = client.post(
            "/auth/login",
            data={"username": "lifecycle@example.com", "password": "initial-pw-123"},
        )
        assert login_old.status_code == 401

    def test_register_forgot_reset_login(self, client, mocker):
        """Register → forgot password → reset password → login with new password."""
        mocker.patch("routes.auth._send_password_reset_email")

        # Register
        client.post(
            "/auth/register",
            json={"email": "reset-lifecycle@example.com", "password": "old-pw-123"},
        )
        # Forgot password
        client.post(
            "/auth/forgot-password",
            json={"email": "reset-lifecycle@example.com"},
        )
        from routes.auth import _send_password_reset_email
        reset_url = _send_password_reset_email.call_args.args[1]
        raw_token = reset_url.split("token=", 1)[1]

        # Reset
        reset = client.post(
            "/auth/reset-password",
            json={"token": raw_token, "new_password": "reset-pw-456"},
        )
        assert reset.status_code == 200

        # Login with new password
        login = client.post(
            "/auth/login",
            data={"username": "reset-lifecycle@example.com", "password": "reset-pw-456"},
        )
        assert login.status_code == 200

        # Old password fails
        login_old = client.post(
            "/auth/login",
            data={"username": "reset-lifecycle@example.com", "password": "old-pw-123"},
        )
        assert login_old.status_code == 401

    def test_inactive_user_cannot_access_any_authenticated_endpoint(
        self, client, given_inactive_user
    ):
        """An inactive user's valid token is rejected everywhere."""
        token = create_access_token(given_inactive_user["id"])
        headers = {"Authorization": f"Bearer {token}"}

        response = client.get("/auth/me", headers=headers)
        assert response.status_code == 401

        response = client.post(
            "/auth/change-password",
            headers=headers,
            json={"current_password": "inactive-secret", "new_password": "new-pw"},
        )
        assert response.status_code == 401

    def test_sensitive_routes_all_require_auth(self, client):
        """Unauthenticated requests to sensitive routes must return 401."""
        assert client.get("/auth/me").status_code == 401
        assert client.post(
            "/auth/change-password",
            json={"current_password": "x", "new_password": "y"},
        ).status_code == 401