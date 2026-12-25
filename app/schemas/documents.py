from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_validator, model_validator

MAX_TITLE_LENGTH = 200
MAX_CONTENT_LENGTH = 500_000


class DocumentSummaryOut(BaseModel):
    id: str
    title: str
    owner_name: str
    updated_at: datetime


class DocumentListOut(BaseModel):
    owned: list[DocumentSummaryOut]
    shared: list[DocumentSummaryOut]


class DocumentOut(BaseModel):
    id: str
    title: str
    content_html: str
    version: int
    role: str
    owner_name: str
    updated_at: datetime


class ShareRequest(BaseModel):
    user_id: int
    role: Literal["viewer", "editor"] = "editor"


class ShareUserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str


class DocumentVersionSummaryOut(BaseModel):
    version: int
    title: str
    saved_by_name: str
    created_at: datetime


class DocumentVersionOut(BaseModel):
    version: int
    title: str
    content_html: str
    saved_by_name: str
    created_at: datetime


class DocumentUpdateRequest(BaseModel):
    version: int
    title: str | None = None
    content_html: str | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Title cannot be empty.")
        if len(trimmed) > MAX_TITLE_LENGTH:
            raise ValueError(
                f"Title cannot exceed {MAX_TITLE_LENGTH} characters."
            )
        return trimmed

    @field_validator("content_html")
    @classmethod
    def validate_content_html(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if len(value) > MAX_CONTENT_LENGTH:
            raise ValueError(
                f"Content cannot exceed {MAX_CONTENT_LENGTH} characters."
            )
        return value

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "DocumentUpdateRequest":
        if self.title is None and self.content_html is None:
            raise ValueError(
                "At least one of title or content_html must be provided."
            )
        return self
