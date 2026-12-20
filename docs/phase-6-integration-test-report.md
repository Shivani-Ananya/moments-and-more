# Moments & More — Phase 6 Integration Test Report

## 1. Environment Verified
- **PostgreSQL**: `moments_postgres` (`postgres:16-alpine`) on port `5433`, restarted and verified accepting connections.
- **MinIO**: `moments_minio` (`cgr.dev/chainguard/minio:latest`) on ports `9000`/`9001`, restarted and verified persistent object storage.
- **Python Backend**: `backend/server.py` wired to `backend/db.py` (PostgreSQL) and `backend/storage.py` (MinIO).
- **Frontend**: React 18 + Vite 6 (`npm run build` → `dist/`).

## 2. Test Scenarios & Results

| Suite | Test | Result |
|---|---|---|
| `tests/test_api.py` | `test_browser_auth_session` | **PASS** |
| `tests/test_api.py` | `test_complete_workflow` (auth, events, guests, tables, seats, boards, invitations, gifts, Secret Santa) | **PASS** |
| `tests/test_migration.py` | `test_placeholder_translation_preserves_literals` | **PASS** |
| `tests/test_migration.py` | `test_postgresql_schema_has_all_tables` | **PASS** |
| `tests/test_migration.py` | `test_sqlite_transaction_commit_and_rollback` | **PASS** |
| `tests/test_security.py` | `test_auth_csrf_cors_and_isolation` (invalid password, 401, CSRF Origin 403, CORS headers, cross-user isolation, invalid share token, logout, expired session) | **PASS** |
| `tests/test_storage.py` | `test_signature_validation_and_size_limit` | **PASS** |
| `tests/test_storage.py` | `test_safe_object_key_prevents_traversal` | **PASS** |
| `tests/test_storage.py` | `test_minio_roundtrip_and_missing_object` | **PASS** |
| `tests/test_reliability.py` | `test_health_and_ready` (`/api/health`, `/api/ready`, `X-Request-ID`) | **PASS** |
| `tests/test_reliability.py` | `test_concurrent_gift_reservations` (5 concurrent threads: 1 `200`, 4 `409`) | **PASS** |
| `tests/test_reliability.py` | `test_rate_limiting` (429 after threshold) | **PASS** |
| Frontend Build | `npm run build` (`vite build`) | **PASS** |

## 3. Bugs Fixed Across Phases 1–5
- Wired `backend/db.py` into `backend/server.py`, scoped SQLite `ALTER TABLE` and `BEGIN IMMEDIATE` to SQLite only, and removed SQLite-only `rowid` from `notifications` query.
- Added `backend/migrations/002_media_object_key.sql` for `media.object_key`.
- Added strict `FRONTEND_ORIGIN` CORS, configurable `COOKIE_SAMESITE`/`COOKIE_SECURE`, and `Origin` CSRF validation.
- Made `POST /api/share/:token/gifts/:gift_id/reserve` atomic using conditional `UPDATE` to prevent concurrent duplicate reservations.
- Centralized `VITE_API_URL`, `credentials: 'include'`, and 15s request timeout in `src/main.jsx`, and added `amplify.yml` SPA rewrite rules.

## 4. Remaining Limitations
- Rate limiting is in-memory per Python process (use Redis-backed rate limiting when scaling to multiple backend instances).
- Automated browser UI E2E (Playwright/Cypress) was not run in this environment; frontend was verified via `vite build` and backend API integration tests.

## 5. Production Readiness Assessment
**Ready for deployment** (single-instance EC2/App Runner + RDS PostgreSQL + S3 + Amplify/Caddy) with environment variables configured per `.env.example`.
