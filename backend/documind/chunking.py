from __future__ import annotations

import re
from dataclasses import dataclass

from .extract import PageText


@dataclass(frozen=True)
class TextChunk:
    ordinal: int
    page: int
    text: str


def chunk_pages(pages: list[PageText], max_chars: int = 900, overlap: int = 120) -> list[TextChunk]:
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    overlap = max(0, min(overlap, max_chars // 2))
    chunks: list[TextChunk] = []
    for page in pages:
        text = re.sub(r"\s+", " ", page.text).strip()
        if not text:
            continue
        start = 0
        while start < len(text):
            end = min(start + max_chars, len(text))
            if end < len(text):
                boundary = max(text.rfind(". ", start, end), text.rfind("? ", start, end), text.rfind("! ", start, end))
                if boundary > start + max_chars // 2:
                    end = boundary + 1
            piece = text[start:end].strip()
            if piece:
                chunks.append(TextChunk(len(chunks), page.page, piece))
            if end >= len(text):
                break
            start = max(start + 1, end - overlap)
    return chunks
