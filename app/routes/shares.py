"""Owner-only document sharing endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import get_current_user, get_db
from app.core.permissions import require_permission
from app.db.models import Document, DocumentShare, User
from app.routes.documents import get_document_or_404
from app.schemas.documents import ShareRequest, ShareUserOut

router = APIRouter(prefix="/api/documents", tags=["shares"])


def _list_share_users(db: Session, doc: Document) -> list[ShareUserOut]:
    users: list[ShareUserOut] = [
        ShareUserOut(
            id=doc.owner.id,
            name=doc.owner.name,
            email=doc.owner.email,
            role="owner",
        )
    ]
    share_stmt = (
        select(DocumentShare)
        .where(DocumentShare.document_id == doc.id)
        .options(selectinload(DocumentShare.user))
        .order_by(DocumentShare.user_id)
    )
    for share in db.scalars(share_stmt):
        users.append(
            ShareUserOut(
                id=share.user.id,
                name=share.user.name,
                email=share.user.email,
                role=share.role,
            )
        )
    return users


@router.get("/{doc_id}/shares", response_model=list[ShareUserOut])
def list_shares(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ShareUserOut]:
    doc = get_document_or_404(db, doc_id)
    require_permission(current_user, doc, "share")
    return _list_share_users(db, doc)


@router.post("/{doc_id}/shares", response_model=list[ShareUserOut])
def share_document(
    doc_id: str,
    payload: ShareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ShareUserOut]:
    doc = get_document_or_404(db, doc_id)
    require_permission(current_user, doc, "share")

    if payload.user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot share a document with yourself.",
        )

    target_user = db.get(User, payload.user_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    existing = db.get(DocumentShare, (doc.id, target_user.id))
    if existing is None:
        db.add(
            DocumentShare(
                document_id=doc.id,
                user_id=target_user.id,
                role=payload.role,
            )
        )
        db.commit()
    elif existing.role != payload.role:
        existing.role = payload.role
        db.commit()

    return _list_share_users(db, doc)


@router.delete(
    "/{doc_id}/shares/{user_id}",
    response_model=list[ShareUserOut],
)
def remove_share(
    doc_id: str,
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ShareUserOut]:
    doc = get_document_or_404(db, doc_id)
    require_permission(current_user, doc, "share")

    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove the document owner.",
        )

    existing = db.get(DocumentShare, (doc.id, user_id))
    if existing is not None:
        db.delete(existing)
        db.commit()

    return _list_share_users(db, doc)
