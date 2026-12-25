"""Convert uploaded .txt, .md, and .docx files into sanitized HTML."""

import html
import io
from pathlib import Path
import re

from fastapi import HTTPException, status
import mammoth
from markdown_it import MarkdownIt

from app.schemas.documents import MAX_CONTENT_LENGTH, MAX_TITLE_LENGTH
from app.services.sanitize import sanitize_html

ALLOWED_EXTENSIONS = {".txt", ".md", ".docx"}
MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB

_MD = MarkdownIt("commonmark", {"html": False})
_H4_TO_H6_OPEN = re.compile(r"<h[4-6](\s[^>]*)?>", re.IGNORECASE)
_H4_TO_H6_CLOSE = re.compile(r"</h[4-6]>", re.IGNORECASE)


def _normalize_headings(raw_html: str) -> str:
    step1 = _H4_TO_H6_OPEN.sub("<h3>", raw_html)
    return _H4_TO_H6_CLOSE.sub("</h3>", step1)


def _convert_txt(data: bytes) -> str:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not decode text file as UTF-8.",
        ) from exc

    normalized = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized:
        return "<p></p>"

    paragraphs = re.split(r"\n{2,}", normalized)
    html_parts: list[str] = []
    for paragraph in paragraphs:
        escaped = html.escape(paragraph)
        with_breaks = escaped.replace("\n", "<br>")
        html_parts.append(f"<p>{with_breaks}</p>")
    return "".join(html_parts)


def _convert_md(data: bytes) -> str:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not decode Markdown file as UTF-8.",
        ) from exc

    return _MD.render(text)


def _convert_docx(data: bytes) -> str:
    try:
        result = mammoth.convert_to_html(
            io.BytesIO(data),
            style_map="u => u",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not read DOCX file.",
        ) from exc

    return result.value


def derive_title(filename: str) -> str:
    stem = Path(filename).stem.strip()
    if not stem:
        return "Untitled document"
    return stem[:MAX_TITLE_LENGTH]


def convert_uploaded_file(filename: str, data: bytes) -> tuple[str, str]:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported file type. Allowed types: .txt, .md, .docx.",
        )

    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="File is too large. Maximum size is 2 MB.",
        )

    if ext == ".txt":
        raw_html = _convert_txt(data)
    elif ext == ".md":
        raw_html = _convert_md(data)
    else:
        raw_html = _convert_docx(data)

    cleaned = sanitize_html(_normalize_headings(raw_html)).strip()
    if not cleaned:
        cleaned = "<p></p>"

    if len(cleaned) > MAX_CONTENT_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Converted document exceeds the maximum supported length.",
        )

    title = derive_title(filename)
    return title, cleaned
