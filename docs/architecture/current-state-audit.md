# Moments & More — Current-State Architecture Audit (Phase 0)

## 1. Existing Architecture Diagram

```mermaid
flowchart LR
  Browser["Browser (React 18 + Vite 6)"] -->|"/api/* (Vite Proxy)"| Server["Python ThreadingHTTPServer (backend/server.py)"]
  Server --> SQLite["SQLite (backend/data/moments.sqlite3, WAL)"]
  Server --> Disk["Local Disk (backend/data/media/)"]
  Server --> Catalog["backend/catalog.json"]
```

## 2. Existing Database ER Diagram

```mermaid
erDiagram
  users ||--o{ sessions : has
  users ||--o{ events : owns
  users ||--o{ boards : owns
  users ||--o{ invitations : owns
  users ||--o{ gift_lists : owns
  users ||--o{ notifications : receives
  events ||--o{ boards : links
  events ||--o{ guests : has
  events ||--o{ guest_groups : has
  events ||--o{ tables : has
  events ||--o{ tasks : has
  events ||--o{ invitations : links
  events ||--o{ gift_lists : links
  boards ||--o{ saved_ideas : contains
  guests ||--o| seats : assigned_to
  tables ||--o{ seats : holds
  gift_lists ||--o{ gifts : contains
  gift_lists ||--o{ participants : has
  gifts ||--o{ contributions : receives
  participants ||--o| assignments : gives
  participants ||--o| assignments : receives
```

## 3. API Endpoint Inventory

| Group | Endpoints | Auth |
|---|---|---|
| Auth & Profile | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `PATCH /api/profile` | Public (register/login) / Session |
| State & Catalog | `GET /api/state`, `GET /api/catalog` | Session / Public |
| Media | `POST /api/media`, `GET /api/media/:file` | Session / Public |
| Events & Seating | `POST/PATCH/DELETE /api/events`, `POST/PATCH/DELETE /api/events/:id/guests`, `POST/PATCH/DELETE /api/events/:id/groups`, `POST/PATCH/DELETE /api/events/:id/tables`, `POST/PATCH/DELETE /api/events/:id/tasks`, `POST /api/events/:id/seat`, `POST /api/events/:id/seating/optimize` | Session (Owner) |
| Boards & Invitations | `POST/DELETE /api/boards`, `POST /api/boards/:id/ideas`, `POST/PATCH/DELETE /api/invitations` | Session (Owner) |
| Gifts, Secret Santa & Surprise Plan | `POST/PATCH/DELETE /api/lists`, `POST /api/lists/:id/share`, `POST /api/lists/:id/draw`, `POST/PATCH/DELETE /api/lists/:id/gifts`, `POST/PATCH/DELETE /api/lists/:id/participants`, `POST/DELETE /api/lists/:id/gifts/:gid/contributions` | Session (Owner) |
| Shared Rooms | `GET /api/share/:token`, `POST /api/share/:token/join`, `POST /api/share/:token/draw`, `POST /api/share/:token/gifts/:gid/reserve`, `POST /api/share/:token/gifts/:gid/purchase`, `POST /api/share/:token/gifts/:gid/contribute` | Public (token) / Session (join, host draw) |

## 4. Dependency Inventory

- **Frontend (`package.json`)**: `react` (`^18.3.1`), `react-dom` (`^18.3.1`), `react-router-dom` (`^6.28.1`), `lucide-react` (`^0.468.0`), `xlsx`, `pdfjs-dist`, `vite` (`^6.0.5`), `@vitejs/plugin-react` (`^4.3.4`).
- **Backend (`backend/server.py`)**: Python standard library only (`http.server`, `sqlite3`, `hashlib`, `hmac`, `secrets`, `json`, `pathlib`).

## 5. Security Findings

1. **Same-Origin Cookie Assumption**: `moments_session` cookie uses `HttpOnly; SameSite=Lax; Path=/` without `Secure` flag, which will fail across separate frontend/backend origins in production.
2. **Local Disk Media**: `POST /api/media` writes to `backend/data/media/` without magic-byte verification beyond base64 header checks.
3. **No Rate Limiting**: `/api/auth/login`, `/api/auth/register`, and `/api/share/:token` lack rate limiting.
4. **No Health/Readiness Endpoints**: Missing `GET /api/health` and `GET /api/ready` for container orchestrators.

## 6. Migration Risk Register

| Risk | Impact | Mitigation |
|---|---|---|
| SQLite-specific SQL (`COLLATE NOCASE`, `?` placeholders, `PRAGMA`) | High | Introduce `backend/db.py` abstraction + PostgreSQL schema (`LOWER(email)` unique index, `%s` placeholders) |
| Ephemeral container disk for uploads | High | Phase 2: S3/MinIO object storage abstraction |
| Cross-origin auth cookies | High | Phase 3/9: `SameSite=None; Secure` + strict CORS |
| Synchronous long-running tasks | Medium | Phase 5: Celery + Redis / optional AWS SAM |

## 7. Proposed Open-Source-First Architecture (AWS-Compatible)

- **Frontend**: React + Vite (`dist/`) served via Caddy/Nginx or AWS Amplify.
- **Backend**: Python API with `backend/db.py` (`psycopg` 3 for PostgreSQL, SQLite fallback for zero-config local dev).
- **Database**: PostgreSQL 16 (Docker Compose locally, Amazon RDS PostgreSQL in AWS).
- **Storage**: MinIO locally, Amazon S3 in production.
- **Async / Monitoring**: Celery + Redis (optional SAM), Zabbix + OpenSearch.

## 8. Ordered Implementation Plan

- **Phase 0**: Current-state audit (`docs/architecture/current-state-audit.md`) — *Completed*.
- **Phase 1**: PostgreSQL database abstraction, schema, Docker Compose, and SQLite-to-PostgreSQL migration utility.
- **Phase 2**: MinIO / S3 object storage abstraction.
- **Phase 3**: Auth, CSRF, CORS, and authorization hardening.
- **Phase 4**: Health checks, structured logging, rate limiting, and reliability.
- **Phase 5–10**: Background jobs, Zabbix/OpenSearch observability, Strands AI proposal, OpenTofu/SAM IaC, frontend config, and full test suite.
