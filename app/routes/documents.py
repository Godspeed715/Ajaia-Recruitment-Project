"""Document CRUD, import, and Markdown export endpoints."""

from datetime import datetime, timezone
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import get_current_user, get_db
from app.core.permissions import require_permission
from app.db.models import Document, DocumentShare, DocumentVersion, User
from app.schemas.documents import (
    DocumentListOut,
    DocumentOut,
    DocumentSummaryOut,
    DocumentUpdateRequest,
)
from app.services.exporter import html_to_markdown, safe_export_filename
from app.services.importer import MAX_UPLOAD_BYTES, convert_uploaded_file
from app.services.sanitize import sanitize_html

router = APIRouter(prefix="/api/documents", tags=["documents"])


def get_document_or_404(db: Session, doc_id: str) -> Document:
    stmt = (
        select(Document)
        .where(Document.id == doc_id)
        .options(selectinload(Document.owner), selectinload(Document.shares))
    )
    doc = db.scalar(stmt)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )
    return doc


def record_version(db: Session, doc: Document, user: User) -> None:
    db.add(
        DocumentVersion(
            document_id=doc.id,
            version=doc.version,
            title=doc.title,
            content_html=doc.content_html,
            saved_by_id=user.id,
        )
    )


def document_to_out(doc: Document, role: str) -> DocumentOut:
    return DocumentOut(
        id=doc.id,
        title=doc.title,
        content_html=doc.content_html,
        version=doc.version,
        role=role,
        owner_name=doc.owner.name,
        updated_at=doc.updated_at,
    )


def _document_to_summary(doc: Document) -> DocumentSummaryOut:
    return DocumentSummaryOut(
        id=doc.id,
        title=doc.title,
        owner_name=doc.owner.name,
        updated_at=doc.updated_at,
    )


@router.get("", response_model=DocumentListOut)
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentListOut:
    owned_stmt = (
        select(Document)
        .where(Document.owner_id == current_user.id)
        .options(selectinload(Document.owner))
        .order_by(Document.updated_at.desc())
    )
    shared_stmt = (
        select(Document)
        .join(DocumentShare, DocumentShare.document_id == Document.id)
        .where(DocumentShare.user_id == current_user.id)
        .options(selectinload(Document.owner))
        .order_by(Document.updated_at.desc())
    )
    owned_docs = db.scalars(owned_stmt).all()
    shared_docs = db.scalars(shared_stmt).all()
    return DocumentListOut(
        owned=[_document_to_summary(doc) for doc in owned_docs],
        shared=[_document_to_summary(doc) for doc in shared_docs],
    )


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def create_document(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    doc = Document(
        owner_id=current_user.id,
        title="Untitled document",
        content_html="<p></p>",
        version=1,
    )
    db.add(doc)
    db.flush()
    record_version(db, doc, current_user)
    db.commit()
    loaded = get_document_or_404(db, doc.id)
    return document_to_out(loaded, "owner")


@router.post(
    "/import",
    response_model=DocumentOut,
    status_code=status.HTTP_201_CREATED,
)
async def import_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    filename = file.filename or ""
    ext = Path(filename).suffix.lower()
    if ext not in {".txt", ".md", ".docx"}:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported file type. Allowed types: .txt, .md, .docx.",
        )

    data = await file.read(MAX_UPLOAD_BYTES + 1)
    title, content_html = convert_uploaded_file(filename, data)

    doc = Document(
        owner_id=current_user.id,
        title=title,
        content_html=content_html,
        version=1,
    )
    db.add(doc)
    db.flush()
    record_version(db, doc, current_user)
    db.commit()
    loaded = get_document_or_404(db, doc.id)
    return document_to_out(loaded, "owner")


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    doc = get_document_or_404(db, doc_id)
    role = require_permission(current_user, doc, "read")
    return document_to_out(doc, role)


@router.get("/{doc_id}/export")
def export_document(
    doc_id: str,
    format: str = Query("md"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    doc = get_document_or_404(db, doc_id)
    require_permission(current_user, doc, "read")

    if format.lower() != "md":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported export format. Supported server format: md.",
        )

    markdown = html_to_markdown(doc.title, doc.content_html)
    filename = safe_export_filename(doc.title, "md")
    return Response(
        content=markdown,
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.patch("/{doc_id}", response_model=DocumentOut)
def update_document(
    doc_id: str,
    payload: DocumentUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    doc = get_document_or_404(db, doc_id)
    role = require_permission(current_user, doc, "write")

    values: dict[str, object] = {
        "version": Document.version + 1,
        "updated_at": datetime.now(timezone.utc),
    }
    if payload.title is not None:
        values["title"] = payload.title
    if payload.content_html is not None:
        values["content_html"] = sanitize_html(payload.content_html)

    result = db.execute(
        update(Document)
        .where(Document.id == doc_id, Document.version == payload.version)
        .values(**values)
    )
    if result.rowcount == 0:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document was modified elsewhere. Copy your changes and reload.",
        )
    db.expire_all()
    updated = get_document_or_404(db, doc_id)
    record_version(db, updated, current_user)
    db.commit()
    return document_to_out(updated, role)
