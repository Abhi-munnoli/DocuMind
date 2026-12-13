from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from documind.config import Settings
from documind.database import Base
from documind.providers import LocalProviders
from documind.api import create_app


ROOT = Path(__file__).resolve().parent / "_runtime"


class FakeEncoder:
    def encode(self, texts: list[str]) -> np.ndarray:
        vectors = []
        for text in texts:
            vector = np.zeros(32, dtype=np.float32)
            for token in text.casefold().split():
                slot = int(hashlib.sha256(token.encode()).hexdigest()[:8], 16) % len(vector)
                vector[slot] += 1
            vectors.append(vector)
        return np.asarray(vectors, dtype=np.float32)


class FakeGenerator:
    def __init__(self, result: str = "DocuMind stores local evidence [S1]."):
        self.result = result
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.result


class FakeProviders:
    def __init__(self):
        self.encoder = FakeEncoder()
        self.generator = FakeGenerator()
        self.config = None

    def rerank(self, query: str, texts: list[str]):
        return None

    def health(self):
        return {
            "embeddings": {"available": True, "model": "test", "loaded": True},
            "ollama": {"available": False, "model": "test"},
            "pdf_extraction": False,
            "ocr": {"available": False, "configured": False},
            "reranker": {"configured": False, "available": False},
        }


@pytest.fixture
def backend():
    if ROOT.exists():
        shutil.rmtree(ROOT)
    ROOT.mkdir(parents=True)
    config = Settings(
        data_dir=ROOT,
        database_url="sqlite://",
        max_upload_bytes=100_000,
        chunk_size=300,
        chunk_overlap=30,
        embedding_model="test",
        cross_encoder_model=None,
        ollama_url="http://127.0.0.1:1",
        ollama_model="test",
        ollama_timeout=1,
        tesseract_cmd=None,
        ocr_enabled=False,
        min_relevance=0.025,
        allowed_origins=("http://localhost:5173",),
    )
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    providers = FakeProviders()
    app = create_app(config, providers, engine)
    yield app, config, providers
    engine.dispose()
    shutil.rmtree(ROOT, ignore_errors=True)
