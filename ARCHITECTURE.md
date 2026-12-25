# Architecture Note

## Overview
Docs Editor is a single FastAPI service serving both the JSON API and a static HTML/CSS/JS frontend, backed by SQLAlchemy (SQLite locally, Neon Postgres in production). No frontend build step is used; TipTap 3 is loaded directly from `esm.sh` with pinned versions (`@tiptap/core@3.35.3` and `@tiptap/starter-kit@3.35.3`).

The backend is layered into `app/core/` (config, database, auth, permissions), `app/db/` (models, seeding), `app/services/` (sanitization, import, export), `app/schemas/`, and `app/routes/`.

## Priorities & Tradeoffs
- **Simplicity & security over feature breadth**: Documents are stored as sanitized HTML (`nh3`) with a strict tag allowlist (`p, br, strong, em, u, h1, h2, h3, ul, ol, li`) and zero attributes. Disallowing arbitrary attributes and scripts eliminates stored XSS at the boundary.
- **No build step / no SPA framework**: Plain HTML + ES modules keep the codebase easy to read, debug, and deploy.
- **Manual saving instead of autosaving**: The initial plan called for a 1-second debounced autosave. In practice, autosaving creates a burst of database writes and redundant version snapshots while a user is mid-sentence—putting unnecessary load on a free-tier database and host. Switching to **manual saving** (via the **Save** button or `Ctrl/Cmd+S`) gives users explicit control over when a new version is persisted, keeps database growth small for version history, and reduces server load. Unsaved changes still show an **Unsaved** status and trigger a `beforeunload` warning before closing the tab.
- **Optimistic concurrency instead of real-time CRDT/OT**: Every save includes the document `version` and executes a conditional `UPDATE ... WHERE id = ? AND version = ?`. If another editor saved first, the server returns `409 Conflict`, and the client pauses saving so the user can copy their text and reload without silently overwriting someone else's work.
- **Append-only version history**: Every create, import, save, and restore records a snapshot in `document_versions` (`version`, `title`, `content_html`, `saved_by_id`, `created_at`). Restoring an older version creates a new incremented version rather than rewriting history.
- **Lightweight exports**:
  - **Markdown** (`GET /api/documents/{id}/export?format=md`) uses a small stdlib `html.parser` converter tailored to the 11 allowed tags—zero extra dependencies.
  - **PDF** is exported client-side via `window.print()` with a `@media print` stylesheet, avoiding heavy native PDF libraries (Pango/Cairo) on free hosting.
- **No migrations tool**: `Base.metadata.create_all()` runs at startup, which keeps setup frictionless for the 4-table schema (`users`, `documents`, `document_versions`, `document_shares`). In a long-lived production app, Alembic would replace this.

## Auth & Session Limitations
- **Mocked login (no passwords)**: Three demo users (`Ada`, `Tunde`, `Chi`) are seeded with no passwords so reviewers can test sharing and permissions immediately in two browser windows. This is strictly for evaluation and would be replaced with proper password hashing or OAuth/SSO in production.
- **Stateless signed cookie & copied-cookie limitation**: Sessions use Starlette's `SessionMiddleware` (signed cookie with `max_age=10800`, `SameSite=Lax`, `Secure` in production) storing only `user_id` and `last_seen`. There is no server-side session table, which means a copied cookie remains valid until it expires (up to 3 hours of inactivity) and cannot be individually revoked on the server. Logging out only clears the cookie on the current browser.

## Role-Based Sharing
`app/core/permissions.py` centralizes authorization in `can(user, doc, action)`:
- `owner`: `read`, `write`, `share`
- `editor`: `read`, `write`
- `viewer`: `read`

Users without any access receive `404` (so document IDs are not leaked); users with access attempting a forbidden action receive `403`. Owners can share as either `editor` or `viewer` and change roles later from the share dialog.

## AI Tools & Manual Verification
AI assistance was used to scaffold the backend modules, static frontend, TipTap integration, and pytest suite against the written specification. Each phase was reviewed and verified with automated tests (`pytest -v`), dependency version pinning (`requirements.txt` and `esm.sh` exact TipTap versions), and interactive checks in the local browser (which led to combining the file input and upload button into a single **Upload file** action, splitting sharing into **viewer** and **editor** roles, replacing autosave with manual save, and organizing `app/` into layers).

## Future Work
- Real authentication (passwords/OAuth), CSRF protection, and server-side session revocation.
- Document deletion, removing shares, and share-to-all links.
- Alembic migrations for schema evolution.
- Version retention limits or diffs between versions.
- Real-time collaborative editing (e.g., Yjs/WebSockets) if concurrent editing becomes a priority.
