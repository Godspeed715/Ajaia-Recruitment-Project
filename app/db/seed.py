"""Seed default demo users without creating duplicates."""

from sqlalchemy.orm import Session

from app.db.models import User

DEMO_USERS = (
    {"id": 1, "name": "Ada", "email": "ada@example.com"},
    {"id": 2, "name": "Tunde", "email": "tunde@example.com"},
    {"id": 3, "name": "Chi", "email": "chi@example.com"},
)


def seed_demo_users(db: Session) -> None:
    """Insert the three demo users if they do not already exist."""
    created = False
    for entry in DEMO_USERS:
        existing = db.get(User, entry["id"])
        if existing is None:
            db.add(User(id=entry["id"], name=entry["name"], email=entry["email"]))
            created = True
    if created:
        db.commit()
