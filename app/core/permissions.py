"""Role-based access control for documents."""

from fastapi import HTTPException, status

from app.db.models import Document, User

ROLE_ACTIONS: dict[str, set[str]] = {
    "owner": {"read", "write", "share"},
    "editor": {"read", "write"},
    "viewer": {"read"},
}


def get_role(user: User, doc: Document) -> str | None:
    """Return the user's role on a document, or None if they have no access."""
    if doc.owner_id == user.id:
        return "owner"
    for share in doc.shares:
        if share.user_id == user.id:
            return share.role
    return None


def can(user: User, doc: Document, action: str) -> bool:
    """Return True if the user is allowed to perform action on doc."""
    role = get_role(user, doc)
    if role is None:
        return False
    return action in ROLE_ACTIONS.get(role, set())


def require_permission(user: User, doc: Document, action: str) -> str:
    """Enforce access, raising 404 for strangers and 403 for forbidden actions."""
    role = get_role(user, doc)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )
    if not can(user, doc, action):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action.",
        )
    return role
