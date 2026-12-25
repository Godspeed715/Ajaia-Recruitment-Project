# Docs Editor

A lightweight Google Docs-style rich-text editor built with **FastAPI**, **SQLAlchemy**, **Postgres/SQLite**, and **TipTap 3**.

## Features
- Mocked login with three seeded demo users (no passwords) and signed cookie sessions with a 3-hour idle timeout.
- Create, rename, edit, manually save (**Save** button or `Ctrl/Cmd+S`), and reopen rich-text documents.
- Version history: every save, import, and restore records a snapshot; owners and editors can restore older versions as a new version.
- Export documents to **Markdown** (server-side download) or **PDF** (client-side via browser print dialog).
- Server-side HTML sanitization with `nh3` on every save and import.
- Optimistic concurrency control (`version` check returning `409 Conflict` on stale saves).
- Sharing (owner only) with **Editor** (read/write) and **Viewer** (read-only) roles. Owned and shared documents are listed separately.
- File import for `.txt`, `.md`, and `.docx` files up to **2 MB** (converted to sanitized HTML; original files are not stored).

## Demo Users
Tables and demo users are created automatically at startup:
1. **Ada** (`ada@example.com`)
2. **Tunde** (`tunde@example.com`)
3. **Chi** (`chi@example.com`)

## Local Setup & Run
Requires Python 3.12+ (developed and verified on Python 3.14.4).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start the server (requires `SESSION_SECRET`):

```bash
SESSION_SECRET=dev-secret uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`.

### Environment Variables
| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `SESSION_SECRET` | Yes | — | Secret used to sign session cookies. App refuses to start without it. |
| `DATABASE_URL` | No | `sqlite:///./local.db` | Database connection URL. Use `postgresql+psycopg://...` in production (Neon). |
| `ENV` | No | `development` | Set to `production` to enable HTTPS-only (`Secure`) session cookies. |

## Running Tests
```bash
.venv/bin/pytest -v
```

Tests run against isolated temporary SQLite databases and cover auth, idle timeout, permissions (`404` for strangers, `403` for restricted actions), viewer/editor sharing, stale version conflicts (`409`), HTML sanitization, formatting persistence, validation (`422`), and file import (`.txt`, `.md`, `.docx`, `415`, `413`, `400`).

## File Import Limits
- Supported types: `.txt`, `.md`, `.docx` (case-insensitive)
- Maximum size: **2 MB** (enforced on both client and server)
- Tables and images in imported files are dropped by sanitization; headings H4–H6 are normalized to H3.
- Maximum saved document HTML length: **500,000 characters**.

## Deployment (Neon + Render)
1. **Neon Postgres**: Create a free database and copy the connection string using the `postgresql+psycopg://` scheme (e.g. `postgresql+psycopg://USER:PASSWORD@HOST/DB?sslmode=require`). Tables (`users`, `documents`, `document_versions`, `document_shares`) and the 3 demo users are created automatically at startup — no migration step needed.
2. **Render Web Service**:
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Environment variables: `DATABASE_URL`, `SESSION_SECRET`, `ENV=production`

> **Note on free hosting:** Render free instances spin down after inactivity, so the **first load** after a cold start may take 30–60 seconds while the container wakes up.
