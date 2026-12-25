# AI Workflow Note

## Tools Used
1. **Claude (web chat)** — Used first to design the system and produce the phased implementation plan (data model, API contract, permissions, sanitization, testing checklist, and scope boundaries). Used again later to iterate on and refine parts of the frontend before bringing those updates back into the codebase.
2. **Antigravity** — Primary workspace where the implementation plan was executed phase by phase (backend API, SQLAlchemy models, static HTML/CSS/JS + TipTap 3 frontend, tests, refactoring, and documentation).

## Where AI Sped Up Work
- Turning the agreed design into a concrete, phase-by-phase build spec with clear acceptance criteria.
- Scaffolding the FastAPI routes, SQLAlchemy models, Pydantic validation, `nh3` sanitization, TipTap 3 integration, and `pytest` suite quickly.
- Producing clean, targeted refactors (splitting `app/` into `core/`, `db/`, `services/`, `schemas/`, and `routes/`) and boilerplate documentation (`README.md`, `ARCHITECTURE.md`).
- Writing unit and integration tests for edge cases (`401` idle timeout, `403` viewer/editor checks, `404` stranger access, `409` stale version conflicts, XSS stripping, and `.txt`/`.md`/`.docx` imports).

## What I Questioned, Changed, or Rejected
Rather than accepting generated code blindly, I questioned how the app worked and modified decisions as I tested it:
- **Inspected auth & sessions**: Asked why passwords were omitted and how `SessionMiddleware` stores sessions (signed cookie holding `user_id` and `last_seen`, 3-hour idle timeout, no server-side session table) to verify the security tradeoffs and ensure they matched the spec.
- **Replaced autosaving with manual saving**: The original plan called for 1-second debounced autosave. I rejected that because it would generate excessive database writes and redundant version snapshots on free-tier hosting. Switched to explicit manual saving (`Save` button + `Ctrl/Cmd+S`) while keeping unsaved-change warnings (`beforeunload`).
- **Combined file upload into one action**: Testing the dashboard showed separate file picker + "Import file" steps felt clunky, so I merged them into a single **Upload file** button with immediate client-side extension and 2 MB checks.
- **Added viewer/editor roles and access removal**: Expanded sharing beyond the initial editor-only scope to support **Viewer** (read-only) and **Editor** (read/write) roles, role switching, and a **Remove** button to revoke access.
- **Refactored flat layout into layers**: When `app/` grew crowded, I restructured it into `core/`, `db/`, `services/`, `schemas/`, and `routes/` (including renaming `app/core/auth.py` → `app/core/dependencies.py`).
- **Added version history & exports**: Added append-only version history with non-destructive restore, server-side Markdown export, and client-side PDF export (`window.print()`), then removed browser URL/date print headers via `@page { margin: 0; }`.
- **Frontend polish via Claude web chat**: Took the frontend to Claude web chat to refine UI details and brought the updated frontend changes back into the project.

## How I Verified Correctness, UX, and Reliability
- **Automated tests**: Ran `.venv/bin/pytest -v` after changes (**2 passed, 0 failed** in `tests/test_app.py`), covering auth, logout, XSS stripping, formatting persistence, stale version conflicts (`409`), sharing (editor/viewer/remove/`403`/`404`), and file imports (`.txt` `201` and `.pdf` `415`).
- **Manual browser testing**: Ran the server locally with `uvicorn app.main:app --reload` and walked through login, document creation, formatting, manual save, refresh persistence, sharing across demo users, file upload, version restore, and PDF print output.
- **Dependency pinning**: Pinned Python package versions in `requirements.txt` and exact TipTap 3 package versions (`3.35.3`) from `esm.sh`.
