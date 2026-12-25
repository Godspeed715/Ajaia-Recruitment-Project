# Submission

## Included Files
- **Source code**:
  - `app/` — FastAPI backend organized into:
    - `app/main.py` — app factory, `SessionMiddleware`, startup table creation & demo-user seeding, router & static mounting
    - `app/core/` — `config.py`, `database.py`, `dependencies.py`, `permissions.py`
    - `app/db/` — `models.py` (`User`, `Document`, `DocumentVersion`, `DocumentShare`), `seed.py`
    - `app/services/` — `sanitize.py`, `importer.py`, `exporter.py`
    - `app/schemas/` — `auth.py`, `documents.py`
    - `app/routes/` — `auth.py`, `documents.py`, `shares.py`, `versions.py`
  - `static/` — plain HTML, CSS, and ES-module JavaScript frontend (`index.html`, `dashboard.html`, `editor.html`, `styles.css`, `js/`)
  - `tests/` — pytest suite (`2 passed, 0 failed`)
  - `requirements.txt` — pinned Python dependencies
- **`README.md`** — local setup, environment variables, run/test commands, demo users, file limits, and Neon + Render deployment instructions
- **`ARCHITECTURE.md`** — design priorities, tradeoffs, manual save decision, auth/cookie limitations, role-based sharing, and future work
- **`AI_WORKFLOW.md`** — AI tools used (Claude web chat + Antigravity), speedups, changes/rejections made during implementation, and verification steps
- **`SUBMISSION.md`** — this manifest

*(Excluded from submission: `.venv/`, `__pycache__/`, `.pytest_cache/`, `local.db`, `.env`.)*

## Links
- **Live product URL**: `<ADD_RENDER_LIVE_URL_HERE>`
- **Walkthrough video URL** (also saved in `video-url.txt`): `<ADD_VIDEO_URL_HERE>`

## Demo Users
1. **Ada** (`ada@example.com`)
2. **Tunde** (`tunde@example.com`)
3. **Chi** (`chi@example.com`)

## Quick Test Command
```bash
.venv/bin/pytest -v
```
