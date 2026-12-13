from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DocumentOut(BaseModel):
    id: str
    filename: str
    media_type: str
    size_bytes: int
    status: str
    page_count: int
    error: str | None = None
    created_at: datetime


class Citation(BaseModel):
    document_id: str
    filename: str
    page: int
    chunk_id: str
    quote: str


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None
    document_ids: list[str] | None = None
    top_k: int = Field(default=8, ge=1, le=20)


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    conversation_id: str
    abstained: bool
    retrieval: dict[str, Any]


class SummaryRequest(BaseModel):
    document_id: str
    max_words: int = Field(default=250, ge=50, le=1000)


class CompareRequest(BaseModel):
    document_ids: list[str] = Field(min_length=2, max_length=10)
    question: str | None = Field(default=None, max_length=2000)


class ConversationOut(BaseModel):
    id: str
    title: str
    created_at: datetime
    messages: list[dict[str, Any]]
