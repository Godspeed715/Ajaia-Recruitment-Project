"""Document version history listing and restore endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import get_current_user, get_db
from app.core.permissions import require_permission
from app.db.models import DocumentVersion, User
from app.routes.documents import (
    document_to_out,
    get_document_or_404,
    record_version,
)
from app.schemas.documents import (
    DocumentOut,
    DocumentVersionOut,
    DocumentVersionSummaryOut,
)
from app.services.sanitize import sanitize_html

router = APIRouter(prefix="/api/documents", tags=["versions"])


@router.get(
    "/{doc_id}/versions",
    response_model=list[DocumentVersionSummaryOut],
)
def list_versions(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DocumentVersionSummaryOut]:
    doc = get_document_or_404(db, doc_id)
    require_permission(current_user, doc, "read")

    stmt = (
        select(DocumentVersion)
        .where(DocumentVersion.document_id == doc.id)
        .options(selectinload(DocumentVersion.saved_by))
        .order_by(DocumentVersion.version.desc())
    )
    rows = db.scalars(stmt).all()
    return [
        DocumentVersionSummaryOut(
            version=row.version,
            title=row.title,
            saved_by_name=row.saved_by.name,
            created_at=row.created_at,
        )
        for row in rows
    ]


@router.get(
    "/{doc_id}/versions/{version}",
    response_model=DocumentVersionOut,
)
def get_version(
    doc_id: str,
    version: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentVersionOut:
    doc = get_document_or_404(db, doc_id)
    require_permission(current_user, doc, "read")

    stmt = (
        select(DocumentVersion)
        .where(
            DocumentVersion.document_id == doc.id,
            DocumentVersion.version == version,
        )
        .options(selectinload(DocumentVersion.saved_by))
    )
    row = db.scalar(stmt)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Version not found.",
        )
    return DocumentVersionOut(
        version=row.version,
        title=row.title,
        content_html=row.content_html,
        saved_by_name=row.saved_by.name,
        created_at=row.created_at,
    )


@router.post(
    "/{doc_id}/versions/{version}/restore",
    response_model=DocumentOut,
)
def restore_version(
    doc_id: str,
    version: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    doc = get_document_or_404(db, doc_id)
    role = require_permission(current_user, doc, "write")

    stmt = select(DocumentVersion).where(
        DocumentVersion.document_id == doc.id,
        DocumentVersion.version == version,
    )
    target = db.scalar(stmt)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Version not found.",
        )

    doc.title = target.title
    doc.content_html = sanitize_html(target.content_html)
    doc.version = doc.version + 1
    doc.updated_at = datetime.now(timezone.utc)
    record_version(db, doc, current_user)
    db.commit()

    updated = get_document_or_404(db, doc.id)
    return document_to_out(updated, role)
