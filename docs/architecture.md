# Architecture Overview

## System Architecture

```
                                  ┌─────────────────────────────────────────────────────────┐
                                  │                   Local Area Network                    │
                                  │                  (Wi-Fi / Ethernet LAN)                 │
                                  └───────────┬─────────────────────────────────┬───────────┘
                                              │                                 │
                                              ▼                                 ▼
                                    ┌───────────────────┐             ┌───────────────────┐
                                    │    Host Machine   │             │   Remote Client   │
                                    │  localhost:5173   │             │ Mobile / Laptop   │
                                    │  localhost:8000   │             │ 192.168.1.x:5173  │
                                    └─────────┬─────────┘             └─────────┬─────────┘
                                              │                                 │
                                              │  HTTP (REST + JWT + Multipart)  │
                                              └────────────────┬────────────────┘
                                                               │ CORS Enabled (LAN Mode)
                                                               ▼
                                    ┌─────────────────────────────────────────────────────┐
                                    │                   FastAPI Backend                   │
                                    │                  0.0.0.0:8000 (LAN)                 │
                                    │                                                     │
                                    │   ┌──────────────────────────────────────────────┐  │
                                    │   │                  API Layer                   │  │
                                    │   │  /health · /auth · /files · /activity · /net │  │
                                    │   └──────────────────────┬───────────────────────┘  │
                                    │                          │                          │
                                    │   ┌──────────────────────▼───────────────────────┐  │
                                    │   │                Services Layer                │  │
                                    │   │  AuthService · FileService · ActivityService │  │
                                    │   │  NetworkService · QuotaService               │  │
                                    │   └──────────────┬───────────────────────────────┘  │
                                    │                  │                                  │
                                    │   ┌──────────────┴───────────────┐                  │
                                    │   │                              │                  │
                                    │   ▼                              ▼                  │
                                    │ ┌─────────────────┐    ┌──────────────────────────┐ │
                                    │ │ Database Layer  │    │  Isolated Storage Layer  │ │
                                    │ │ SQLAlchemy ORM  │    │  storage/<user_id>/...   │ │
                                    │ │ (SQLite / PG)   │    │  (UUID on Disk + Metadata│ │
                                    │ └─────────────────┘    └──────────────────────────┘ │
                                    └─────────────────────────────────────────────────────┘
```

---

## Directory Structure

```
Personalized-Cloud-Computing/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            ← FastAPI app entry point, lifecycle & CORS setup
│   │   ├── api/               ← Route handlers (controllers)
│   │   │   ├── __init__.py
│   │   │   ├── health.py      ← GET /api/health
│   │   │   ├── auth.py        ← POST /register, /login, /me, /password, PUT /profile
│   │   │   ├── files.py       ← POST /upload, /folder, GET /list, /download, DELETE
│   │   │   ├── shares.py      ← POST /api/shares, GET /api/public/share/{token} (Sprint 7)
│   │   │   ├── activity.py    ← GET /api/activity/feed, /stats, /storage-categories
│   │   │   ├── network.py     ← GET /api/network/info (Sprint 5)
│   │   │   └── admin.py       ← GET /metrics, /users, PUT /quota, PATCH /status, /role (Sprint 6)
│   │   ├── core/              ← Application configuration & utilities
│   │   │   ├── __init__.py
│   │   │   ├── config.py      ← Pydantic settings, dynamic CORS origins
│   │   │   ├── security.py    ← Bcrypt password hashing, JWT & require_admin guard
│   │   │   ├── network.py     ← Socket-based LAN IP auto-detection (Sprint 5)
│   │   │   ├── admin_cli.py   ← Admin bootstrap & account promotion CLI (Sprint 6)
│   │   │   ├── backup_cli.py  ← Backup creation/listing/pruning CLI (Sprint 10)
│   │   │   └── middleware.py  ← Security headers & sliding-window rate limiter (Sprint 11)
│   │   ├── database/          ← Database engine & session
│   │   │   ├── __init__.py
│   │   │   └── session.py     ← SQLAlchemy sessionmaker & Base
│   │   ├── models/            ← SQLAlchemy database models
│   │   │   ├── __init__.py
│   │   │   ├── user.py        ← User account, roles & quota tracking
│   │   │   ├── file.py        ← File and folder metadata, parent hierarchy
│   │   │   ├── share_link.py  ← Public share links with tokens, expiry & passwords (Sprint 7)
│   │   │   └── activity.py    ← Audit logging & user action records (Sprint 4)
│   │   ├── schemas/           ← Pydantic request/response schemas
│   │   │   ├── __init__.py
│   │   │   ├── auth.py        ← User schemas, login/register validation
│   │   │   ├── file.py        ← File/folder schemas, quota responses
│   │   │   ├── sharing.py     ← Share link creation, response & public info (Sprint 7)
│   │   │   ├── activity.py    ← Activity feed, stats, category breakdown
│   │   │   ├── network.py     ← Network info response schema
│   │   │   ├── admin.py       ← System metrics & user admin schemas (Sprint 6)
│   │   │   └── ai.py          ← Local AI assistant schemas (Sprint 12)
│   │   └── services/          ← Business logic & storage management
│   │       ├── __init__.py
│   │       ├── auth.py        ← Authentication & profile service
│   │       ├── file.py        ← File storage, UUID hashing, folder recursion
│   │       ├── sharing.py     ← Share link tokens, validation, download control (Sprint 7)
│   │       ├── activity.py    ← Audit log generation & analytics queries
│   │       ├── system.py      ← Real-time host telemetry via psutil (Sprint 6)
│   │       ├── admin.py       ← User directory, quotas & account suspension (Sprint 6)
│   │       ├── object_store.py ← Pluggable local filesystem / MinIO S3 storage (Sprint 10)
│   │       ├── backup.py      ← Portable .tar.gz DB + object backups & retention (Sprint 10)
│   │       └── ai.py          ← Optional Ollama local LLM client & text extractor (Sprint 12)
│   ├── alembic/               ← Alembic migration environment (Sprint 8)
│   │   ├── env.py             ← Dynamic URL resolution, metadata & batch mode
│   │   ├── script.py.mako     ← Migration revision template
│   │   └── versions/
│   │       └── 0001_initial_schema.py ← Baseline schema (users, files, activities, share_links)
│   ├── alembic.ini            ← Alembic CLI config (credentials kept in .env)
│   ├── requirements.txt
│   ├── requirements-dev.txt   ← Test dependencies (`pytest`, `httpx`) (Sprint 11)
│   ├── pytest.ini             ← pytest configuration (Sprint 11)
│   ├── tests/                 ← Isolated unittest/pytest integration test suite (Sprint 11)
│   ├── Dockerfile             ← Non-root Python 3.12 FastAPI image (Sprint 9)
│   ├── entrypoint.sh          ← Auto-runs Alembic migrations then execs Uvicorn
│   ├── .dockerignore
│   ├── .env.example
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── api/               ← Frontend API client modules
│   │   │   ├── client.js      ← Dynamic Axios base URL resolution (LAN aware)
│   │   │   ├── auth.js        ← Auth API calls & token handling
│   │   │   ├── files.js       ← File upload/download/folder API
│   │   │   ├── shares.js      ← File sharing & public download API (Sprint 7)
│   │   │   ├── activity.js    ← Activity log & analytics API
│   │   │   ├── network.js     ← Network info API (Sprint 5)
│   │   │   └── admin.js       ← Metrics & user management API (Sprint 6)
│   │   ├── components/        ← Modular UI widgets & components
│   │   │   ├── Navbar.jsx
│   │   │   ├── Sidebar.jsx
│   │   │   ├── StorageUsageWidget.jsx
│   │   │   ├── StorageBreakdownWidget.jsx
│   │   │   ├── RecentFilesWidget.jsx
│   │   │   ├── ActivityTimelineWidget.jsx
│   │   │   ├── ProfileSecurityWidget.jsx
│   │   │   ├── NetworkStatusWidget.jsx (Sprint 5)
│   │   │   ├── AdminRoute.jsx (Sprint 6)
│   │   │   └── admin/         ← Admin control plane widgets (Sprint 6)
│   │   │       ├── SystemResourceGauges.jsx
│   │   │       ├── SystemHostInfoWidget.jsx
│   │   │       └── UserManagementTable.jsx
│   │   ├── pages/             ← Application route views
│   │   │   ├── LandingPage.jsx
│   │   │   ├── LoginPage.jsx
│   │   │   ├── SignupPage.jsx
│   │   │   ├── DashboardPage.jsx
│   │   │   ├── FilesPage.jsx
│   │   │   ├── SharesPage.jsx (Sprint 7)
│   │   │   ├── SharedFilePage.jsx (Sprint 7)
│   │   │   └── AdminPage.jsx  (Sprint 6)
│   │   ├── context/           ← React Context (AuthContext)
│   │   ├── main.jsx           ← React entry point
│   │   ├── App.jsx            ← Root component & routing
│   │   └── index.css          ← Tailwind CSS v4 design system
│   ├── index.html
│   ├── vite.config.js         ← Vite dev server (host: '0.0.0.0')
│   ├── Dockerfile             ← Multi-stage Node 22 -> Nginx 1.27 Alpine image (Sprint 9)
│   ├── nginx.conf             ← SPA fallback + /api/ reverse proxy to backend
│   ├── .dockerignore
│   └── package.json
├── docs/
│   ├── architecture.md        ← This file
│   ├── user-guide.md          ← Feature verification & operational guide
│   └── lan-setup.md           ← LAN deployment & multi-device access guide
├── docker/                    ← Container notes & future Sprint 10+ extensions
├── docker-compose.yml         ← PostgreSQL 16 + FastAPI + Nginx stack (Sprint 9)
├── .env.docker.example        ← Environment template for Docker Compose
├── .gitignore
└── README.md
```

---

## Layered Architecture & Design Rules

The backend strictly separates responsibilities into distinct layers:

| Layer     | Directory  | Responsibility                                       | Depends On       |
|-----------|------------|------------------------------------------------------|------------------|
| **API**   | `api/`     | HTTP routing, request parsing, response formatting   | Services         |
| **Services** | `services/` | Business logic, permissions, file IO, quota limits | Database, Models |
| **Database** | `database/` | Connection pooling, session management, transactions | SQLAlchemy       |
| **Models**| `models/`  | Relational database schema & ORM mappings           | SQLAlchemy       |
| **Schemas**| `schemas/` | Pydantic data validation & JSON serialization        | Pydantic         |
| **Core**  | `core/`    | Security, token generation, environment & networking | Standard Lib     |

**Architectural Rules**:
1. **Separation of Concerns**: Controllers (API routes) never contain raw database queries or direct filesystem operations. They delegate to dedicated Service classes.
2. **User Isolation**: Storage is strictly partitioned under `storage/<user_id>/`. File system paths are decoupled from logical user paths via UUID disk storage.
3. **LAN Resilience**: The frontend dynamically computes backend target hosts at runtime based on `window.location.hostname`, allowing seamless operation on localhost or any LAN IP without rebuilds.

---

## Network & Multi-Device Access (Sprint 5)

### 1. Host Interface Binding
The server binds to `0.0.0.0`, allowing incoming connections across all physical and wireless network adapters.

### 2. Socket-Based IP Resolution
```
OS Kernel Routing Table
       ↓
UDP Socket Probe (8.8.8.8:80) [No Packets Sent]
       ↓
Primary Outbound LAN IP Extracted (e.g. 192.168.1.42)
       ↓
Injected into CORS Origins & /api/network/info
```

### 3. Dynamic Client Origin Handling
When a user visits `http://192.168.1.42:5173`:
- Frontend resolves base API URL to `http://192.168.1.42:8000/api`
- Backend CORS middleware validates origin `http://192.168.1.42:5173`
- Full access is granted with standard JWT authentication

---

## Technology Stack

| Technology       | Purpose                                                    |
|------------------|------------------------------------------------------------|
| **FastAPI**      | High-performance async Python backend & auto OpenAPI docs |
| **SQLAlchemy**   | Enterprise-grade Python ORM & transaction management       |
| **SQLite / PG**  | Development database with clear production migration path  |
| **React 18**     | Component-driven reactive single-page frontend             |
| **Vite**         | Next-gen frontend tooling with 0.0.0.0 LAN dev server     |
| **Tailwind CSS v4** | Modern utility-first styling with dark mode & tokens     |
| **Bcrypt & JWT** | Cryptographic password hashing & stateless session auth   |
| **psutil**       | Hardware and process resource telemetry & health monitoring |

---

## Administration & System Resource Monitoring (Sprint 6)

### 1. Control Plane & Role-Based Access Control
The platform implements explicit role separation (`user` vs `admin`) enforced via the `require_admin` dependency:
- Endpoints under `/api/admin/*` reject unauthorized requests with HTTP 401 or non-admin requests with HTTP 403.
- Client-side routes (`/admin`) are guarded via `AdminRoute.jsx` which redirects non-admin users to `/dashboard`.
- Prevent self-lockout: An administrator cannot suspend their own account or demote themselves if they are the sole active administrator.

### 2. Live Telemetry Engine (`psutil`)
```
Host Kernel / Hardware
       ↓ psutil
SystemMetricsService (app/services/system.py)
       ↓
GET /api/admin/metrics
       ↓ (Polling intervals: 3s / 5s / 10s / paused)
SystemResourceGauges.jsx & SystemHostInfoWidget.jsx
```
- **CPU**: Real-time utilization %, logical & physical core counts, and clock frequencies.
- **RAM**: Used vs total physical memory and non-swapped available memory.
- **Disk**: Partition saturation and free space for the user storage mount point.
- **Process**: Memory footprint (RSS) and active worker thread counts of the FastAPI ASGI process.

### 3. User Directory & Quota Control Plane
- Aggregated multi-user storage analytics via SQLAlchemy functions (`func.coalesce(func.sum(File.size_bytes), 0)`).
- Dynamic quota adjustments (`PUT /api/admin/users/{id}/quota`) supporting preset and custom byte allocations.
- Account suspension/activation (`PATCH /api/admin/users/{id}/status`) immediately preventing suspended users from authenticating.
- Full auditability: All administrative interventions are recorded in the `Activity` audit trail.

---

## File Sharing & Public Links (Sprint 7)

### 1. Token-Based Sharing Architecture
```
Authenticated User (Owner)
       ↓ POST /api/shares { file_id, password, expires_in_hours, max_downloads }
ShareLink Service generates cryptographically unguessable UUID4 Token
       ↓
Share URL: http://<HOST>:5173/s/<token>
       ↓
Anonymous Recipient
       ↓ GET /api/public/share/<token> (Metadata: name, size, mime_type, password status)
SharedFilePage.jsx (Public view)
       ↓ POST /api/public/share/<token>/download { password? }
File validated (expiration, download limits, bcrypt password check)
       ↓ Stream binary
Browser Download Dialog
```

### 2. Multi-Layer Security Controls
- **UUID4 Nonces**: Share tokens contain 128-bit entropy, rendering enumeration and brute-force guessing mathematically infeasible.
- **Bcrypt Password Hash**: Optional password protection hashes secrets with salted Bcrypt before persisting to SQLite/PostgreSQL.
- **Time-to-Live (TTL)**: Optional expiration timestamps automatically return HTTP 410 Gone once elapsed.
- **Download Capping**: Optional max download quotas increment on successful stream and lock links upon saturation.
- **Instant Revocation**: Owners can revoke access at any time (`PATCH /api/shares/{id}/revoke`), instantly invalidating the token.

---

## Database Migrations & PostgreSQL Readiness (Sprint 8)

### 1. Dialect-Aware Engine Configuration
`backend/app/database/session.py` configures SQLAlchemy automatically based on `DATABASE_URL`:
- **SQLite (dev)**: passes `check_same_thread=False` and runs `Base.metadata.create_all()` at startup for zero-config local setup.
- **PostgreSQL (prod)**: normalizes legacy `postgres://` URLs to `postgresql://`, enables `pool_pre_ping=True`, and configures `pool_size`, `max_overflow`, and `pool_recycle` via `.env`. Schema creation is delegated to Alembic (`AUTO_CREATE_TABLES=false`).

### 2. Alembic Migration Pipeline
```
SQLAlchemy Models (users, files, activities, share_links)
       ↓ app.models -> Base.metadata
alembic/env.py (reads DATABASE_URL from app.core.config)
       ↓
alembic upgrade head  ──►  SQLite (batch mode) / PostgreSQL (QueuePool)
```
- **No hardcoded credentials**: `alembic.ini` leaves `sqlalchemy.url` blank; `env.py` loads `settings.resolved_database_url` and escapes `%` for ConfigParser safety.
- **Baseline revision**: `0001_initial_schema.py` creates `users`, `files`, `activities`, and `share_links` with `BigInteger` byte columns, cascading foreign keys, and indexes matching the ORM models.
- **Common commands** (run from `backend/`):
  - `alembic upgrade head` — apply all migrations
  - `alembic downgrade -1` — roll back latest revision
  - `alembic revision --autogenerate -m "describe change"` — generate new migration
  - `alembic stamp head` — mark an existing pre-Alembic SQLite database as migrated

---

## Containerized Infrastructure (Sprint 9)

### Service Topology (`docker-compose.yml`)
```
LAN / Browser Client (localhost:5173 or <LAN_IP>:5173)
       ↓ HTTP
frontend (Nginx 1.27 Alpine, :80 ← host :5173)
  ├── Static SPA bundle (React/Vite build with VITE_API_URL=relative)
  └── /api/* reverse proxy (streaming, client_max_body_size 60m)
       ↓ internal bridge network (cloud_net)
backend (Python 3.12 slim, non-root appuser, :8000)
  ├── entrypoint.sh runs `alembic upgrade head`, then execs Uvicorn
  ├── cloud_storage volume mounted at /app/storage
       ↓ internal bridge network (cloud_net)
db (PostgreSQL 16 Alpine, internal only — not published to host)
  └── postgres_data volume mounted at /var/lib/postgresql/data
```

### Key Hardening & Operational Choices
- **Non-root backend**: `backend/Dockerfile` runs Uvicorn as `appuser` (UID `10001`), owning `/app/storage` so mounted volumes inherit writable permissions.
- **Same-origin API proxy**: building the frontend with `VITE_API_URL=relative` keeps API calls on the same origin as the Nginx container, avoiding CORS issues on LAN/mobile clients.
- **Ordered startup**: `depends_on` with `condition: service_healthy` ensures Postgres is ready before Alembic runs, and backend passes `/api/health` before Nginx starts serving.
- **Data durability**: database state (`postgres_data`) and uploaded files (`cloud_storage`) live in named Docker volumes independent of container rebuilds.

---

## Cloud Infrastructure Services (Sprint 10)

### 1. Pluggable Storage Backend (`object_store.py`)
Both authenticated file routes (`/api/files/*`) and public share downloads (`/api/public/share/{token}/download`) delegate byte persistence to `get_storage_backend()`:
- **`local` (default for non-Docker dev)**: user-isolated filesystem at `storage/<user_id>/<uuid>` with strict path-traversal rejection.
- **`minio` (default in Docker Compose)**: S3-compatible object storage using the `minio` SDK, automatic bucket provisioning, and 64 KB streaming HTTP downloads.

### 2. Portable Backups (`backup.py` & `backup_cli.py`)
- Produces timestamped `backup-YYYYMMDDTHHMMSSZ.tar.gz` archives containing `manifest.json`, a database snapshot (`sqlite3.Connection.backup()` for SQLite; `pg_dump` or portable JSON export for PostgreSQL), and all objects from the active storage backend.
- Retention policy (`BACKUP_RETENTION_COUNT`, default `7`) automatically prunes oldest archives.
- Accessible both via CLI (`python -m app.core.backup_cli create|list|prune`) and admin-only REST routes (`/api/admin/backups`).

### 3. Expanded Health Monitoring (`api/health.py`)
- `GET /api/health` (public): checks both database connectivity and storage backend readiness alongside backup count/latest timestamp.
- `GET /api/health/detailed` (admin-only): reports database dialect, storage backend endpoint/latency ms, and full backup retention stats.

---

## Testing & Security Hardening (Sprint 11)

### 1. Security Middleware (`backend/app/core/middleware.py`) & Nginx
- **`SecurityHeadersMiddleware`**: attaches `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, and `Content-Security-Policy` (skipped on `/docs`, `/redoc`, `/openapi.json` so Swagger UI/ReDoc still render). Emits `Strict-Transport-Security` only on HTTPS requests so HTTP LAN access continues to work.
- **`RateLimitMiddleware`**: thread-safe sliding-window per-IP limiter (`20/min` on `/api/auth/login` & `/register`, `30/min` on `/api/public/share/*`, `120/min` general `/api/*`, `/api/health` exempt). Trusts `X-Real-IP` / `X-Forwarded-For` / `X-Forwarded-Proto` **only** when `TRUST_PROXY_HEADERS=true` (set in Docker Compose behind Nginx).
- **Middleware ordering**: `CORS` → `SecurityHeaders` → `RateLimit` → route handler, so even HTTP `429` responses carry security and CORS headers.
- **Startup secret check**: logs a security warning if `DEBUG=false` and `SECRET_KEY` is still the default placeholder.
- **Nginx hardening**: `server_tokens off;` plus matching baseline security headers in `frontend/nginx.conf`.

### 2. Automated Test Suites
- **Backend (`backend/tests/`)**: runs cleanly out of the box with `python -m unittest discover -s tests -v` or with `pytest` once `requirements-dev.txt` is installed. Uses isolated temp SQLite DBs, temp storage, and temp backup folders.
- **Frontend (`frontend/vitest.config.js`, `frontend/src/**/*.test.*`)**: Vitest + React Testing Library specs for dynamic API URL resolution and `ProtectedRoute` access guards.

---

## Optional Local AI Assistant (Sprint 12)
- Disabled by default (`AI_ENABLED=false`) and packaged under an opt-in Docker Compose profile (`--profile ai`) so deployments without GPUs/RAM stay lightweight.
- `backend/app/services/ai.py` talks exclusively to a local Ollama server (`OLLAMA_BASE_URL`, default `http://localhost:11434` / `http://ollama:11434`) using Python stdlib `urllib`.
- Enforces file ownership (`file.owner_id == user.id`), supports text/code/config formats across both local and MinIO storage, truncates context at `AI_MAX_CONTEXT_CHARS`, applies a dedicated rate-limit bucket (`15/min`), and never logs prompt text.
- Frontend `/assistant` (`AssistantPage.jsx`) surfaces live Ollama status, model selection, document attachment, and one-click summarization.

---

## Project Roadmap

- [x] **Sprint 1** — Project Foundation & Architecture Setup
- [x] **Sprint 2** — Authentication, Authorization & User Isolation (JWT, Bcrypt)
- [x] **Sprint 3** — Personal Cloud Storage Engine (Upload, Download, Folder hierarchy, Quotas)
- [x] **Sprint 4** — Cloud Dashboard & Activity System (Analytics, Feed, Profile Management)
- [x] **Sprint 5** — LAN Private Cloud Deployment (0.0.0.0 binding, Network Info, Multi-device UI)
- [x] **Sprint 6** — Administration & Resource Monitoring (`psutil` CPU/RAM/Disk metrics, User mgmt)
- [x] **Sprint 7** — File Sharing & Collaboration Subsystem (Public links, tokens, expiry)
- [x] **Sprint 8** — PostgreSQL & Database Migrations (PostgreSQL driver, Alembic)
- [x] **Sprint 9** — Docker & Containerized Infrastructure (Dockerfiles, Docker Compose)
- [x] **Sprint 10** — Cloud Infrastructure Services (MinIO Object Storage, Backups)
- [x] **Sprint 11** — Automated Test Suites & Security Hardening (`pytest`, `vitest`, rate limits)
- [x] **Sprint 12** — Optional Local AI Assistant (Ollama, local LLM document intelligence)
