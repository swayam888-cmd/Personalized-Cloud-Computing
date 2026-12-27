# 📘 User Guide: How to Run & Verify All Features

**Personalized Cloud Infrastructure for Secure Data Storage and Management**  
*Comprehensive operational manual and feature testing guide covering Sprint 1 through Sprint 12.*

---

## 📑 Table of Contents

1. [How to Run the Servers](#1-how-to-run-the-servers)
2. [Feature Verification Guide](#2-feature-verification-guide)
   - [Sprint 1: System Health & API Docs](#sprint-1-system-health--api-docs)
   - [Sprint 2: Authentication & Access Control](#sprint-2-authentication--access-control)
   - [Sprint 3: Cloud File & Folder Storage Engine](#sprint-3-cloud-file--folder-storage-engine)
   - [Sprint 4: Analytics Dashboard & Activity Logs](#sprint-4-analytics-dashboard--activity-logs)
   - [Sprint 5: LAN Multi-Device Deployment](#sprint-5-lan-multi-device-deployment)
   - [Sprint 6: Administration & Resource Monitoring](#sprint-6-administration--resource-monitoring)
   - [Sprint 7: File Sharing & Collaboration](#sprint-7-file-sharing--collaboration)
   - [Sprint 8: PostgreSQL & Database Migrations](#sprint-8-postgresql--database-migrations)
   - [Sprint 9: Docker & Containerized Infrastructure](#sprint-9-docker--containerized-infrastructure)
   - [Sprint 10: Cloud Infrastructure Services (MinIO, Backups & Health)](#sprint-10-cloud-infrastructure-services-minio-backups--health)
   - [Sprint 11: Testing & Security Hardening](#sprint-11-testing--security-hardening)
   - [Sprint 12: Optional Local AI Assistant (Ollama)](#sprint-12-optional-local-ai-assistant-ollama)
3. [Step-by-Step 10-Minute Verification Checklist](#3-step-by-step-10-minute-verification-checklist)
4. [Troubleshooting & FAQs](#4-troubleshooting--faqs)

---

## 1. How to Run the Servers

To operate the personalized cloud platform, two processes must run:
1. **FastAPI Backend Server** (Port `8000`)
2. **Vite + React Frontend Server** (Port `5173`)

### 🔹 Terminal 1: Start Backend Server

```bash
# 1. Navigate to the backend directory
cd backend

# 2. Activate Python virtual environment
source venv/bin/activate       # On macOS / Linux
# venv\Scripts\activate        # On Windows

# 3. Ensure environment variables exist
# (If not created yet: cp .env.example .env)

# 4. Start the FastAPI ASGI server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

> **Note on `--host 0.0.0.0`**: This binds the backend to all physical and wireless network cards so devices on your Wi-Fi can access the API.

---

### 🔹 Terminal 2: Start Frontend Server

```bash
# 1. Navigate to the frontend directory
cd frontend

# 2. Start the Vite development server
npm run dev
```

The terminal will display:
```
  VITE v8.x.x  ready in 200 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: http://<YOUR_LAN_IP>:5173/
```

---

## 2. Feature Verification Guide

### Sprint 1: System Health & API Docs

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **Backend Health** | Open `http://localhost:8000/api/health` | Returns `{"status": "healthy", "database": "connected", ...}` with HTTP 200. |
| **Interactive API Docs** | Open `http://localhost:8000/docs` | Interactive Swagger UI displaying all available API endpoints categorized by tag. |
| **Alternative Docs** | Open `http://localhost:8000/redoc` | Clean ReDoc documentation for all API routes and schemas. |

---

### Sprint 2: Authentication & Access Control

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **User Registration** | Navigate to `http://localhost:5173/signup`. Enter a unique username, valid email, and secure password (≥ 8 characters). | Account is created, user is automatically logged in or redirected to `/login`, and initial storage folder is initialized. |
| **User Login** | Go to `http://localhost:5173/login`. Enter registered credentials. | Successful authentication stores JWT token in browser `localStorage` and redirects to `/dashboard`. |
| **Route Protection** | Open an incognito/private browser tab and directly enter `http://localhost:5173/dashboard` or `http://localhost:5173/files`. | App automatically intercepts unauthorized access and redirects back to `/login`. |
| **Logout** | Click the **Sign Out** button in the sidebar. | JWT token is cleared from `localStorage` and user is redirected to `/login`. |

---

### Sprint 3: Cloud File & Folder Storage Engine

Navigate to the **Files** page (`http://localhost:5173/files`):

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **File Upload** | Click **Upload File** button or drag-and-drop any document/image into the upload dropzone. | Progress indicator finishes, file appears in the list with proper icon, file size, upload timestamp, and MIME type. |
| **Folder Creation** | Click **New Folder**, enter a name (e.g., `Projects` or `Photos`), and confirm. | Folder appears in the directory with a folder icon and `0 items`. |
| **Folder Navigation** | Double-click or click on the created folder. | Navigates inside the folder. The breadcrumb path updates (e.g., `Home > Projects`). |
| **Nested Uploads** | Upload a file while inside a folder. | File is stored strictly inside that folder without appearing in root. |
| **File Download** | Click the **Download** action button on any uploaded file. | Browser downloads the exact binary file with its original filename. |
| **File / Folder Rename** | Click the options menu (`...`) on a file or folder and select **Rename**. | Name updates in database and updates instantly in the UI. |
| **Delete** | Click the **Delete** button and confirm. | File or folder is permanently removed. For folders, all nested children are deleted recursively. |
| **Storage Quota Enforcement** | Check user quota in the sidebar or try uploading a file exceeding max size (default 50 MB) or exceeding total quota. | System blocks upload and returns an error notifying that storage quota is exceeded. |
| **Physical Isolation** | Inspect `backend/storage/<user_id>/` in your terminal. | Files are stored under dedicated user directories with UUID filenames on disk, preventing path collisions and tampering. |

---

### Sprint 4: Analytics Dashboard & Activity Logs

Navigate to the **Dashboard** page (`http://localhost:5173/dashboard`):

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **Storage Usage Meter** | Look at the **Storage Usage** card at top left. | Displays exact used MB/GB, total quota (e.g. 1024 MB), and an animated visual progress bar with percentage. |
| **Category Breakdown** | Look at the **Storage Breakdown** card. | Visual color-coded bars categorize your storage into **Documents**, **Images**, **Media**, and **Other**. |
| **Recent Files Widget** | View the **Recent Files** section. | Shows the 5 most recently uploaded or modified files with direct quick-action buttons (Download / View). |
| **Activity Timeline** | Scroll to the **Activity Timeline** widget. | Full audit trail displaying recent actions: `LOGIN`, `UPLOAD`, `CREATE_FOLDER`, `DELETE`, etc., with timestamps and IP records. |
| **Profile Management** | In the **Account & Security** widget, edit your display username or email and click Save. | Profile updates immediately without requiring relogin. |
| **Password Change** | In the Security card, input current password and a new password (≥ 8 characters). | Password is updated securely using Bcrypt hashing, and the action is recorded in the activity log. |

---

### Sprint 5: LAN Multi-Device Deployment

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **Network Status Widget** | On the dashboard, locate the **Network Status** card. | Shows Server Host, Status (`LAN Accessible`), and your machine's primary Wi-Fi/LAN IP address. |
| **One-Click URL Copy** | Click the **Copy** button next to the LAN URL. | URL (e.g. `http://192.168.1.42:5173`) is copied to system clipboard with a "Copied!" checkmark feedback. |
| **Mobile Access** | Connect your smartphone or tablet to the **same Wi-Fi**. Open browser (Safari / Chrome) and go to `http://<YOUR_LAN_IP>:5173`. | Mobile-responsive cloud login screen loads seamlessly. |
| **Mobile File Upload** | Log in on your phone, navigate to **Files**, and upload a photo directly from your camera roll. | Photo uploads over local Wi-Fi. Refreshing your desktop shows the photo immediately! |
| **Public Discovery Endpoint** | In any browser, open `http://<YOUR_LAN_IP>:8000/api/network/info`. | Returns JSON with server hostname, LAN IP, and connectivity status without requiring authentication. |

---

### Sprint 6: Administration & Resource Monitoring

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **Admin CLI Bootstrap** | In terminal, run: `cd backend && ./venv/bin/python -m app.core.admin_cli list` | Formatted table lists all users, their role (`USER` / `ADMIN`), and active status. |
| **Promote User to Admin** | Run: `./venv/bin/python -m app.core.admin_cli promote demo` | Terminal outputs: `Successfully updated demo to role: ADMIN`. |
| **Admin Console Access** | Log in as an admin user. Notice the **Admin** shield button appears in the navbar. Click it (or visit `/admin`). | Admin Console opens with control plane header, live system telemetry meters, and tabs. |
| **Role-Based Route Guard** | In an incognito tab or logged in as a normal user (`role='user'`), navigate directly to `/admin`. | The `AdminRoute` guard automatically intercepts unauthorized access and redirects back to `/dashboard`. |
| **Live Telemetry Gauges** | On `/admin`, view the **System Metrics & Health** tab. | Real-time meters display CPU utilization %, RAM used/total, Disk partition saturation, and server uptime. |
| **Live Polling Controls** | Switch polling interval between `3s`, `5s`, `10s`, and `Off`, or click the manual refresh icon. | Metrics update live at the chosen interval with a "Live" status indicator. |
| **User Directory Overview** | Switch to the **User Accounts & Quotas** tab. | Overview cards display total accounts, active users, administrators, and aggregate allocated vs consumed storage. |
| **Search & Filter Users** | Type in the search box or filter by Role / Status dropdowns. | Table filters accounts instantly without full page reloads. |
| **Modify Storage Quota** | Click **Quota** next to any user. Choose a preset (`2 GB`, `5 GB`, etc.) or input custom GB and click Apply. | User quota is updated instantly and an `ADMIN_UPDATE_QUOTA` event is recorded in the audit activity log. |
| **Suspend Account** | Click **Suspend** on any user and confirm. | Account status changes to `Suspended`. If the suspended user attempts to log in, they receive HTTP 403 "Account is deactivated". |
| **Self-Lockout Safeguard** | On your own admin account row, attempt to click Suspend or Demote yourself. | Buttons are disabled or return HTTP 400 with a clear warning preventing self-lockout. |

---

### Sprint 7: File Sharing & Collaboration

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **Generate Public Share Link** | On `/files`, hover over any file and click the **Share** (link) icon. Click **Create Link**. | Modal generates a UUID4 public link (e.g. `http://localhost:5173/s/<token>`) with one-click copy. |
| **Password Protection** | In the Share modal, specify a password (e.g. `secret123`) before clicking **Create Link**. | Share link is created. Visiting `/s/<token>` prompts for the password before allowing download. |
| **Expiration Limits** | Set expiration to 1 hour or 24 hours. | Share records `expires_at`. After expiration, public download returns HTTP 410 Gone with expired badge. |
| **Download Limits** | Set max downloads (e.g. 2). | After 2 downloads, link automatically deactivates and returns HTTP 410 Gone. |
| **Anonymous Download** | Open an incognito tab and visit `http://localhost:5173/s/<token>`. | Public page loads file preview (name, size, MIME type) and download button without requiring user login. |
| **Manage Shared Links** | Click **Shared** in the top navigation bar (or visit `/shares`). | Dedicated control dashboard lists all active/expired/revoked share links with download counts and actions. |
| **Instant Link Revocation** | On `/shares`, click the **Revoke** icon on an active share link. | Status changes to `Revoked` and any subsequent access to the public URL immediately returns 404/error. |
| **Audit Trail Integration** | Check the Activity Timeline on `/dashboard`. | Every share link creation and revocation is recorded (`SHARE`, `REVOKE_SHARE`) in the audit log. |

---

### Sprint 8: PostgreSQL & Database Migrations

Run all commands below from the `backend/` directory with your virtual environment activated:

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **PostgreSQL Configuration** | Set `DATABASE_URL=postgresql://user:pass@localhost:5432/cloud_db` in `backend/.env` (optional tuning: `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_RECYCLE`). | Engine enables `QueuePool` with `pool_pre_ping=True` and disables auto `create_all()` so Alembic manages the schema. |
| **Fresh Migration Run** | Run `alembic upgrade head` against an empty database. | Creates `users`, `files`, `activities`, `share_links`, and `alembic_version` tables with all indexes and foreign keys. |
| **Existing SQLite Adoption** | On a pre-Alembic `cloud.db`, run `alembic stamp head`. | Marks the existing database at `0001_initial_schema` without altering data. |
| **Schema Drift Check** | Run `alembic check`. | Outputs `No new upgrade operations detected.` confirming ORM models match migrations. |
| **PostgreSQL Offline DDL** | Run `alembic -x db_url=postgresql://user:pass@localhost:5432/cloud_db upgrade head --sql`. | Prints valid PostgreSQL DDL (`BIGINT`, `BOOLEAN`, `CASCADE` FKs, unique indexes) without requiring a live server. |
| **Rollback Verification** | Run `alembic downgrade base` on a disposable test database. | Cleanly drops all four tables in reverse dependency order. |

---

### Sprint 9: Docker & Containerized Infrastructure

Run all commands below from the repository root (requires Docker Desktop / Docker Engine running):

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **Environment Setup** | Run `cp .env.docker.example .env` and set strong `POSTGRES_PASSWORD` and `SECRET_KEY` values. | `.env` stays untracked (ignored by `.gitignore`) and supplies runtime config to Compose. |
| **Compose Validation** | Run `docker compose config --quiet`. | Exits with code `0` and no schema/variable warnings. |
| **Build & Start Stack** | Run `docker compose up --build -d`. | Starts `cloud-db` (Postgres 16), `cloud-backend` (FastAPI + Alembic), and `cloud-frontend` (Nginx) in healthy order. |
| **Container Health** | Run `docker compose ps`. | All three services show status `Up ... (healthy)`. |
| **Auto-Migrations** | Run `docker compose logs backend`. | Shows `[entrypoint] Running database migrations (alembic upgrade head)...` before Uvicorn startup. |
| **SPA & Reverse Proxy** | Open `http://localhost:5173/dashboard` and upload a file on `/files`. | Deep routes load via Nginx SPA fallback, and `/api/` requests proxy cleanly to `backend:8000` with zero CORS errors. |
| **Volume Persistence** | Run `docker compose down && docker compose up -d`. | Users, metadata (`postgres_data`), and uploaded files (`cloud_storage`) survive container recreation. |
| **Admin Bootstrap (Docker)** | Run `docker compose exec backend python -m app.core.admin_cli list`. | Displays registered accounts inside PostgreSQL. |

---

### Sprint 10: Cloud Infrastructure Services (MinIO, Backups & Health)

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **Storage Backend Switching** | Set `STORAGE_BACKEND=local` (default dev) or `STORAGE_BACKEND=minio` (default Docker Compose) in `.env`. | Uploads, downloads, deletes, and public share links work seamlessly on either backend using the same `<user_id>/<uuid>` key. |
| **MinIO Console (Docker)** | With Compose running, visit `http://127.0.0.1:9001`. | Opens MinIO web console showing the `cloud-files` bucket and stored object keys. |
| **Expanded Public Health** | Visit `http://localhost:8000/api/health`. | Returns `status`, `database`, `storage` (`backend`, `status`), `backups` (`count`, `latest_backup`), and `version`. |
| **Detailed Admin Health** | Call `GET /api/health/detailed` with an admin Bearer token. | Returns database dialect, storage endpoint/latency ms, and full backup retention stats. |
| **Create Backup via CLI** | Run `cd backend && ./venv/bin/python -m app.core.backup_cli create`. | Produces `backend/backups/backup-<timestamp>Z.tar.gz` containing `manifest.json`, DB snapshot, and stored objects. |
| **Admin Backup API** | Call `GET /api/admin/backups`, `POST /api/admin/backups`, `GET /api/admin/backups/{filename}/download`, or `DELETE /api/admin/backups/{filename}` as admin. | Lists, triggers, downloads, and deletes archives while logging `ADMIN_BACKUP` / `ADMIN_DELETE_BACKUP` events. |
| **Retention Pruning** | Set `BACKUP_RETENTION_COUNT=7` (or run `python -m app.core.backup_cli prune --keep 3`). | Automatically removes older archives beyond the retention limit. |

---

### Sprint 11: Testing & Security Hardening

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **Security Headers** | Run `curl -I http://localhost:8000/api/health`. | Includes `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, and `Content-Security-Policy` (skipped on `/docs`). |
| **Rate Limiting** | Send >20 requests/min to `/api/auth/login`. | Returns HTTP `429 Too Many Requests` with `Retry-After` and `X-RateLimit-Remaining: 0`. |
| **Backend Test Suite (built-in)** | Run `cd backend && ./venv/bin/python -m unittest discover -s tests -v`. | All auth, security, storage, MinIO streaming, sharing, admin RBAC, and backup tests pass in isolated temp directories. |
| **Backend Test Suite (pytest)** | Install `pip install -r requirements-dev.txt`, then run `pytest`. | Runs the exact same test suite via pytest. |
| **Frontend Test Suite (Vitest)** | Run `cd frontend && npm install -D vitest jsdom @testing-library/react @testing-library/jest-dom && npm test`. | Runs `client.test.js` and `ProtectedRoute.test.jsx` via Vitest + React Testing Library. |

---

### Sprint 12: Optional Local AI Assistant (Ollama)

| Feature | How to Check | Expected Result |
| :--- | :--- | :--- |
| **Safe Default (Disabled)** | Open `/assistant` with default `AI_ENABLED=false`. | Shows `AI Disabled` badge and setup instructions; `POST /api/ai/chat` returns HTTP `503`. |
| **Enable via Docker Profile** | Run `AI_ENABLED=true docker compose --profile ai up -d` then `docker compose exec ollama ollama pull llama3.2:3b`. | Starts optional `cloud-ollama` container (`ollama_data` volume) reachable internally at `http://ollama:11434`. |
| **Local Status & Models** | Refresh `/assistant` (or call `GET /api/ai/status`). | Badge switches to `Ollama Ready` and model dropdown lists installed local models. |
| **Document Summary / Q&A** | Select a root text/markdown/code file and click **Summarize Document** or ask a question. | Returns local model response with timing and truncation indicator; logs `AI_SUMMARIZE` / `AI_QUERY` without storing prompt content. |

---

## 3. Step-by-Step 10-Minute Verification Checklist

Follow this quick walkthrough to verify the full cloud pipeline from start to finish:

```
[ ] Step 1: Open Terminal & start Backend (uvicorn app.main:app --host 0.0.0.0 --port 8000)
[ ] Step 2: Open Terminal & start Frontend (npm run dev)
[ ] Step 3: Open browser to http://localhost:5173 (redirects to /login)
[ ] Step 4: Click "Sign up" and register account: demo_user / demo@cloud.local / Pass1234!
[ ] Step 5: Verify automatic redirect to Dashboard (/dashboard)
[ ] Step 6: Verify Network Status widget shows your Wi-Fi LAN IP (e.g. 192.168.x.x)
[ ] Step 7: Navigate to "Files" via sidebar (/files)
[ ] Step 8: Click "New Folder" -> create "Sprint_Demo"
[ ] Step 9: Open "Sprint_Demo" folder and click "Upload File" -> upload any image/PDF
[ ] Step 10: Click the Download icon on the uploaded file -> verify download matches original
[ ] Step 11: Click the Share icon on the uploaded file -> create a public link with optional password
[ ] Step 12: Open an Incognito window -> visit the copied /s/<token> link -> verify public download works
[ ] Step 13: Navigate to "Shared" in navbar (/shares) -> verify the share link appears, then test Revoke
[ ] Step 14: Return to Dashboard (/dashboard) -> verify Storage Meter & Category Breakdown updated
[ ] Step 15: Verify Activity Timeline records: REGISTER, LOGIN, CREATE_FOLDER, UPLOAD, SHARE, REVOKE_SHARE
[ ] Step 16: (LAN Test) Open your phone's browser, connect to Wi-Fi, visit http://<LAN_IP>:5173
[ ] Step 17: Log in with demo_user on your phone -> verify you see the uploaded file
[ ] Step 18: Click "Sign Out" on desktop -> verify token wiped and redirect to /login
```

---

## 4. Troubleshooting & FAQs

### Q1: My phone says "Cannot Connect to the Server" (Connection Timed Out)?
- **Check Wi-Fi Network**: Both the server computer and your mobile phone must be on the **same Wi-Fi network**.
- **Check Firewall**: Ensure your computer's firewall allows incoming connections on ports `8000` (FastAPI) and `5173` (Vite).
- **AP Isolation**: Some public or university Wi-Fi networks block device-to-device communication ("Client Isolation"). For best testing, use a private home Wi-Fi or turn on Mobile Hotspot from your phone.

### Q2: How do I reset or start with a fresh database?
- Stop the backend server.
- Delete the local database file: `rm backend/cloud.db`
- Delete user storage folder: `rm -rf backend/storage/*`
- Restart backend server. The database tables will automatically re-initialize cleanly.

### Q3: Where are my files stored physically?
- All physical files are stored in `backend/storage/<user_id>/<file_uuid>`.
- The real filename and folder structure are safely maintained in the database metadata table, preventing path injection attacks and naming conflicts.
