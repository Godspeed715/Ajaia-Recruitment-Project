"""FastAPI dependencies for database sessions and authenticated users."""

import time

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import SESSION_MAX_AGE
from app.db.models import User


def get_db(request: Request):
    """Yield a database session per request."""
    session_factory = request.app.state.session_factory
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def current_timestamp() -> int:
    """Return the current Unix timestamp in seconds."""
    return int(time.time())


def get_current_user(
    request: Request, db: Session = Depends(get_db)
) -> User:
    """Validate the signed session cookie, enforce idle timeout, and return the user."""
    user_id = request.session.get("user_id")
    last_seen = request.session.get("last_seen")

    if user_id is None or last_seen is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
        )

    now = current_timestamp()
    if not isinstance(last_seen, (int, float)) or (now - last_seen) > SESSION_MAX_AGE:
        request.session.clear()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired due to inactivity.",
        )

    user = db.get(User, user_id)
    if user is None:
        request.session.clear()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
        )

    request.session["last_seen"] = now
    return user
