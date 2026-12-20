"""Authentication, credential CRUD, and route-protection tests."""

import os
import hashlib
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import database
import auth_security
from main import app


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(prefix="trackflow-auth-test-")
        self.auth_db = Path(self.temp_dir.name) / "auth.json"
        self.db_patch = patch.object(database, "AUTH_DB_PATH", self.auth_db)
        self.db_patch.start()
        self.secret_patch = patch.dict(os.environ, {"JWT_SECRET_KEY": "test-only-secret"})
        self.secret_patch.start()
        self.client = TestClient(app)
        self.mail_patch = patch("routes.auth._send_password_reset_email")
        self.send_reset_email = self.mail_patch.start()

    def tearDown(self):
        self.client.close()
        self.mail_patch.stop()
        self.secret_patch.stop()
        self.db_patch.stop()
        self.temp_dir.cleanup()

    def _create_account_and_login(self) -> tuple[str, dict]:
        created = self.client.post(
            "/users",
            json={"email": "first@example.com", "password": "safe-password-123"},
        )
        self.assertEqual(created.status_code, 201, created.text)
        user = database.get_user_by_id(created.json()["id"])
        login = self.client.post(
            "/auth/login",
            data={"username": "first@example.com", "password": "safe-password-123"},
        )
        self.assertEqual(login.status_code, 200)
        return user["id"], {"Authorization": f"Bearer {login.json()['access_token']}"}

    def test_login_hashes_password_and_returns_token_with_tinydb_user_id(self):
        user = database.create_user("person@example.com", auth_security.hash_password("correct-horse"))
        self.assertNotEqual(user["hashed_password"], "correct-horse")
        self.assertTrue(auth_security.verify_password("correct-horse", user["hashed_password"]))
        response = self.client.post(
            "/auth/login", data={"username": "person@example.com", "password": "correct-horse"}
        )
        self.assertEqual(response.status_code, 200)
        claims = auth_security.jwt.decode(
            response.json()["access_token"], "test-only-secret", algorithms=["HS256"]
        )
        self.assertEqual(claims["sub"], user["id"])
        self.assertIn("exp", claims)

    def test_invalid_credentials_and_expired_tokens_are_rejected(self):
        database.create_user("person@example.com", auth_security.hash_password("correct-horse"))
        bad_login = self.client.post(
            "/auth/login", data={"username": "person@example.com", "password": "wrong"}
        )
        self.assertEqual(bad_login.status_code, 401)
        expired_token = auth_security.jwt.encode(
            {"sub": "1", "exp": 1}, "test-only-secret", algorithm="HS256"
        )
        response = self.client.get("/users", headers={"Authorization": f"Bearer {expired_token}"})
        self.assertEqual(response.status_code, 401)

    def test_registration_rejects_bcrypt_oversized_passwords(self):
        response = self.client.post(
            "/auth/register",
            json={"email": "long-password@example.com", "password": "x" * 73},
        )
        self.assertEqual(response.status_code, 422)

    def test_sensitive_routes_require_valid_session(self):
        self.assertEqual(self.client.get("/api/suppliers").status_code, 401)
        self.assertEqual(self.client.post("/api/incidents", json={}).status_code, 401)
        self.assertEqual(self.client.get("/users").status_code, 401)
        self.assertEqual(self.client.get("/auth/me").status_code, 401)
        self.assertEqual(self.client.get("/profiles/1").status_code, 401)
        self.assertEqual(self.client.get("/health").status_code, 200)

    def test_credential_crud_never_returns_password_hash(self):
        owner_id, headers = self._create_account_and_login()
        self.assertEqual(self.client.get("/auth/me", headers=headers).json(), {
            "id": owner_id,
            "email": "first@example.com",
            "role": "user",
            "is_active": True,
        })
        created = self.client.post(
            "/users", headers=headers,
            json={"email": "second@example.com", "password": "another-password"},
        )
        self.assertEqual(created.status_code, 201, created.text)
        user_id = created.json()["id"]
        self.assertNotIn("password", created.json())
        self.assertNotIn("hashed_password", created.json())
        self.assertEqual(created.json()["role"], "user")
        self.assertTrue(created.json()["is_active"])
        self.assertEqual(self.client.get("/users", headers=headers).status_code, 200)
        self.assertEqual(self.client.get(f"/users/{user_id}", headers=headers).status_code, 200)
        self.assertEqual(self.client.patch(
            f"/users/{user_id}", headers=headers,
            json={"password": "updated-password"},
        ).status_code, 403)
        self.assertEqual(self.client.delete(f"/users/{user_id}", headers=headers).status_code, 403)
        changed = self.client.patch(
            f"/users/{owner_id}", headers=headers,
            json={"password": "updated-password"},
        )
        self.assertEqual(changed.status_code, 400)
        self.assertTrue(auth_security.verify_password(
            "safe-password-123", database.get_user_by_id(owner_id)["hashed_password"]
        ))
        self.assertEqual(self.client.delete(f"/users/{owner_id}", headers=headers).status_code, 204)
        self.assertIsNotNone(database.get_user_by_id(user_id))

    def test_inactive_users_cannot_login_or_use_existing_tokens(self):
        user = database.create_user(
            "inactive@example.com",
            auth_security.hash_password("inactive-password"),
            is_active=False,
        )
        login = self.client.post(
            "/auth/login",
            data={"username": "inactive@example.com", "password": "inactive-password"},
        )
        self.assertEqual(login.status_code, 401)
        token = auth_security.create_access_token(user["id"])
        self.assertEqual(
            self.client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code,
            401,
        )

    def test_only_admins_can_change_role_or_active_state(self):
        owner_id, headers = self._create_account_and_login()
        self.assertEqual(
            self.client.patch(
                f"/users/{owner_id}", headers=headers, json={"role": "admin"}
            ).status_code,
            403,
        )
        admin = database.create_user(
            "admin@example.com",
            auth_security.hash_password("admin-password"),
            role="admin",
        )
        admin_login = self.client.post(
            "/auth/login",
            data={"username": "admin@example.com", "password": "admin-password"},
        )
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
        self.assertEqual(
            self.client.patch(
                f"/users/{owner_id}", headers=admin_headers, json={"is_active": False}
            ).status_code,
            403,
        )
        self.assertIsNotNone(database.get_user_by_id(admin["id"]))

    def test_profiles_are_separate_and_linked_by_user_uuid(self):
        user = database.create_user("profile@example.com", auth_security.hash_password("profile-password"))
        login = self.client.post(
            "/auth/login", data={"username": "profile@example.com", "password": "profile-password"}
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        created = self.client.post(
            f"/profiles/{user['id']}", headers=headers,
            json={"display_name": "Taylor", "phone": "+1-555-0100", "address": "Test address"},
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["user_uuid"], user["id"])
        self.assertNotIn("display_name", database.get_user_by_id(user["id"]))
        updated = self.client.patch(
            f"/profiles/{user['id']}", headers=headers, json={"display_name": "Taylor Updated"}
        )
        self.assertEqual(updated.json()["display_name"], "Taylor Updated")
        self.assertEqual(self.client.get(f"/profiles/{user['id']}", headers=headers).status_code, 200)
        self.assertEqual(self.client.delete(f"/profiles/{user['id']}", headers=headers).status_code, 204)
        self.client.post(
            f"/profiles/{user['id']}", headers=headers,
            json={"display_name": "Taylor Again"},
        )
        self.assertEqual(self.client.delete(f"/users/{user['id']}", headers=headers).status_code, 204)
        self.assertIsNone(database.get_profile_by_user_id(user["id"]))

    def test_forgot_password_has_generic_response_and_stores_only_token_hash(self):
        user = database.create_user("recover@example.com", auth_security.hash_password("old-password"))
        known = self.client.post("/auth/forgot-password", json={"email": "recover@example.com"})
        unknown = self.client.post("/auth/forgot-password", json={"email": "missing@example.com"})
        self.assertEqual(known.status_code, 200)
        self.assertEqual(known.json(), unknown.json())
        self.send_reset_email.assert_called_once()
        reset_url = self.send_reset_email.call_args.args[1]
        raw_token = reset_url.split("token=", 1)[1]
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        auth_db = database._auth_db()
        try:
            stored = auth_db.table("password_reset_tokens").get(
                lambda item: item.get("token_hash") == token_hash
            )
            self.assertIsNotNone(stored)
            self.assertNotEqual(stored["token_hash"], raw_token)
            self.assertEqual(stored["user_id"], user["id"])
        finally:
            auth_db.close()

    def test_reset_password_updates_and_invalidates_single_use_token(self):
        user = database.create_user("reset@example.com", auth_security.hash_password("old-password"))
        self.client.post("/auth/forgot-password", json={"email": "reset@example.com"})
        raw_token = self.send_reset_email.call_args.args[1].split("token=", 1)[1]
        response = self.client.post(
            "/auth/reset-password", json={"token": raw_token, "new_password": "brand-new-password"}
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(auth_security.verify_password(
            "brand-new-password", database.get_user_by_id(user["id"])["hashed_password"]
        ))
        reused = self.client.post(
            "/auth/reset-password", json={"token": raw_token, "new_password": "another-password"}
        )
        self.assertEqual(reused.status_code, 400)

    def test_expired_and_invalid_reset_tokens_are_rejected(self):
        user = database.create_user("expired@example.com", auth_security.hash_password("old-password"))
        raw_token = "expired-test-token"
        database.create_password_reset_token(
            user["id"], hashlib.sha256(raw_token.encode()).hexdigest(),
            (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(),
        )
        expired = self.client.post(
            "/auth/reset-password", json={"token": raw_token, "new_password": "new-password"}
        )
        invalid = self.client.post(
            "/auth/reset-password", json={"token": "not-issued", "new_password": "new-password"}
        )
        self.assertEqual(expired.status_code, 400)
        self.assertEqual(invalid.status_code, 400)
        self.assertTrue(auth_security.verify_password(
            "old-password", database.get_user_by_id(user["id"])["hashed_password"]
        ))

    def test_change_password_verifies_current_password_and_invalidates_reset_links(self):
        user = database.create_user("change@example.com", auth_security.hash_password("old-password"))
        headers = {"Authorization": f"Bearer {auth_security.create_access_token(user['id'])}"}
        invalid = self.client.post(
            "/auth/change-password", headers=headers,
            json={"current_password": "wrong-password", "new_password": "new-password"},
        )
        self.assertEqual(invalid.status_code, 400)
        database.create_password_reset_token(
            user["id"], "old-reset-hash", (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
        )
        changed = self.client.post(
            "/auth/change-password", headers=headers,
            json={"current_password": "old-password", "new_password": "new-password"},
        )
        self.assertEqual(changed.status_code, 200, changed.text)
        self.assertTrue(auth_security.verify_password(
            "new-password", database.get_user_by_id(user["id"])["hashed_password"]
        ))
        self.assertEqual(self.client.post(
            "/auth/reset-password", json={"token": "old-reset-hash", "new_password": "third-password"}
        ).status_code, 400)

    def test_email_delivery_failure_remains_generic_and_discards_token(self):
        database.create_user("delivery@example.com", auth_security.hash_password("old-password"))
        self.send_reset_email.side_effect = RuntimeError("mail provider unavailable")
        response = self.client.post("/auth/forgot-password", json={"email": "delivery@example.com"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["message"],
            "If that address is in our system, you'll receive a password reset link.",
        )
        auth_db = database._auth_db()
        try:
            self.assertEqual(auth_db.table("password_reset_tokens").all(), [])
        finally:
            auth_db.close()


if __name__ == "__main__":
    unittest.main()
