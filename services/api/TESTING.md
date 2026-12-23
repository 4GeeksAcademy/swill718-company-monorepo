# Testing Guide — TrackFlow Authentication API

## Quick start

```bash
# From the monorepo root
uv run pytest services/api/tests/ -v

# Or directly from the API directory
cd services/api
uv run pytest tests/ -v
```

## Prerequisites

Test dependencies are declared in the monorepo `pyproject.toml` under `[tool.uv]`:

- `pytest` — test runner
- `pytest-cov` — coverage reporting
- `pytest-mock` — mocking support (provides the `mocker` fixture)
- `httpx` — async HTTP client (used by FastAPI `TestClient`)

Install them with:

```bash
uv add --dev pytest pytest-cov pytest-mock httpx
```

## Running the tests

### All auth tests

```bash
cd services/api && uv run pytest tests/ -v
```

### A single test class

```bash
cd services/api && uv run pytest tests/test_auth_endpoints.py::TestLogin -v
```

### A single test

```bash
cd services/api && uv run pytest tests/test_auth_endpoints.py::TestLogin::test_happy_path_returns_valid_jwt_with_correct_subject -v
```

### With coverage

```bash
cd services/api && uv run pytest tests/ --cov=auth_security --cov=routes/auth --cov-report=term-missing -v
```

### Running the original unittest suite (legacy)

The original `test_auth.py` file uses `unittest.TestCase` and is still available:

```bash
cd services/api && uv run python -m unittest test_auth -v
```

## Test organisation

```
services/api/tests/
├── __init__.py              # Makes the directory a package
├── conftest.py              # Shared fixtures (isolated DB, test client, token helpers)
└── test_auth_endpoints.py   # All auth endpoint unit tests (53 tests)
```

### conftest.py — fixtures

| Fixture | Purpose |
|---|---|
| `_isolated_db` (autouse) | Replaces every TinyDB path with a temp file — tests never touch live data |
| `client` | FastAPI `TestClient` sharing the patched DB |
| `given_user` | A pre-created active user (`test-user@example.com`) |
| `given_admin_user` | A pre-created admin user |
| `given_inactive_user` | A pre-created deactivated user |
| `auth_header` | Bearer token for `given_user` |
| `admin_auth_header` | Bearer token for the admin |

Also provides token-building helpers:
- `build_expired_token()` — JWT with `exp` in the past
- `build_token_with_missing_sub()` — JWT without a `sub` claim
- `build_token_with_bad_signature()` — JWT signed with a different key

### test_auth_endpoints.py — test cases (53 tests)

Grouped by endpoint:

| Class | Endpoint | Tests |
|---|---|---|
| `TestRegister` | `POST /auth/register` | 10 tests |
| `TestLogin` | `POST /auth/login` | 7 tests |
| `TestMe` | `GET /auth/me` | 8 tests |
| `TestForgotPassword` | `POST /auth/forgot-password` | 5 tests |
| `TestResetPassword` | `POST /auth/reset-password` | 5 tests |
| `TestChangePassword` | `POST /auth/change-password` | 6 tests |
| `TestAuthSecurityFunctions` | `auth_security.py` (unit) | 6 tests |
| `TestTokenValidation` | JWT edge cases | 2 tests |
| `TestAuthLifecycle` | Cross-endpoint scenarios | 4 tests |

## What is tested (happy path / edge case / failure mode)

For **every** endpoint the suite covers:

- **Happy path**: the primary success scenario (e.g. valid credentials → 200 + token)
- **Edge cases**: boundary values (empty password, short password, bcrypt 72-byte limit, 128-char max, whitespace stripping, case-insensitive email, duplicate email)
- **Failure modes**: invalid credentials, expired token, bad signature, missing `sub` claim, inactive user, deleted user, malformed JWT, duplicate email (409), missing auth header (401)

### Logic-level assertions (not HTTP plumbing)

- Token `sub` claim matches TinyDB user id
- Token `exp` is a future timestamp
- Password is bcrypt-hashed (never stored in plaintext)
- Reset tokens are SHA-256 hashed (never stored as raw value)
- Forgot-password response is *identical* for known and unknown emails
- Reset tokens are single-use (second attempt → 400)
- Email delivery failure rolls back the stored token
- Password change invalidates outstanding reset tokens
- Inactive user tokens are rejected at every endpoint

## Design principles

1. **Isolation**: every test gets a fresh TinyDB in a `tempfile.TemporaryDirectory`
2. **Deterministic secrets**: `JWT_SECRET_KEY` is fixed to `"test-only-secret"` so tokens can be inspected and forged
3. **No external calls**: email sending is mocked; the `_send_password_reset_email` function is tested for *when* it is called but the actual HTTP call is never made
4. **No test interdependence**: fixtures are scoped per-function; no shared mutable state