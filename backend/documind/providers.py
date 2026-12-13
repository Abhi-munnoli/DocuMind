from __future__ import annotations

import json
import logging
import os
import shutil
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from .config import Settings, settings

logger = logging.getLogger("documind.providers")


class Encoder(Protocol):
    def encode(self, texts: list[str]) -> np.ndarray: ...


class Generator(Protocol):
    def generate(self, prompt: str) -> str: ...


class EmbeddingUnavailable(RuntimeError):
    pass


def _is_model_cached(model_name: str) -> bool:
    model_path = Path(model_name).expanduser()
    if model_path.exists():
        return True
    cache_root = Path(os.getenv(
        "HUGGINGFACE_HUB_CACHE",
        str(Path(os.getenv("HF_HOME", str(Path.home() / ".cache" / "huggingface"))) / "hub"),
    ))
    repository = cache_root / f"models--{model_name.replace('/', '--')}"
    sentence_cache = Path.home() / ".cache" / "torch" / "sentence_transformers" / model_name.replace("/", "_")
    return repository.exists() or sentence_cache.exists()


class SentenceTransformerEncoder:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self._model = None
        self._lock = threading.Lock()

    def _get_model(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    try:
                        from sentence_transformers import SentenceTransformer
                    except ImportError as exc:
                        raise EmbeddingUnavailable("sentence-transformers is not installed") from exc
                    try:
                        os.environ.setdefault("HF_HUB_OFFLINE", "1")
                        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
                        self._model = SentenceTransformer(self.model_name)
                        logger.info("Loaded embedding model model=%s", self.model_name)
                    except Exception as exc:
                        logger.warning("Embedding model unavailable (%s)", type(exc).__name__)
                        raise EmbeddingUnavailable("embedding model could not be loaded") from exc
        return self._model

    def encode(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        try:
            vectors = np.asarray(self._get_model().encode(texts, normalize_embeddings=True), dtype=np.float32)
            logger.debug(
                "Encoded texts model=%s count=%d dimension=%d normalized=true",
                self.model_name, len(texts), vectors.shape[1] if vectors.ndim == 2 else 0,
            )
            return vectors
        except EmbeddingUnavailable:
            raise
        except Exception as exc:
            logger.warning("Embedding failed (%s)", type(exc).__name__)
            raise EmbeddingUnavailable("embedding inference failed") from exc


@dataclass
class OllamaGenerator:
    url: str = settings.ollama_url
    model: str = settings.ollama_model
    timeout: float = settings.ollama_timeout

    def generate(self, prompt: str) -> str:
        body = json.dumps({
            "model": self.model, "prompt": prompt, "stream": False,
            "options": {"temperature": 0},
        }).encode("utf-8")
        request = urllib.request.Request(
            self.url.rstrip("/") + "/api/generate",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            answer = payload.get("response")
            if not isinstance(answer, str) or not answer.strip():
                raise RuntimeError("Ollama returned an empty response")
            return answer.strip()
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
            logger.info("Generation unavailable (%s)", type(exc).__name__)
            raise RuntimeError("Local Ollama generation is unavailable") from exc

    def health(self) -> dict[str, str | bool]:
        try:
            request = urllib.request.Request(self.url.rstrip("/") + "/api/tags", method="GET")
            with urllib.request.urlopen(request, timeout=min(self.timeout, 3)) as response:
                payload = json.loads(response.read().decode("utf-8"))
            models = [item.get("name", "") for item in payload.get("models", [])]
            return {"available": True, "model": self.model, "model_installed": self.model in models}
        except Exception:
            return {"available": False, "model": self.model, "model_installed": False}


class LocalProviders:
    def __init__(self, config: Settings = settings):
        self.encoder: Encoder = SentenceTransformerEncoder(config.embedding_model)
        self.generator: Generator = OllamaGenerator(config.ollama_url, config.ollama_model, config.ollama_timeout)
        self.config = config
        self._cross_encoder = None
        self._cross_error: str | None = None

    def rerank(self, query: str, texts: list[str]) -> list[float] | None:
        if not self.config.cross_encoder_model:
            return None
        try:
            if self._cross_encoder is None:
                os.environ.setdefault("HF_HUB_OFFLINE", "1")
                os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
                from sentence_transformers import CrossEncoder

                self._cross_encoder = CrossEncoder(self.config.cross_encoder_model)
                logger.info("Loaded reranker model=%s", self.config.cross_encoder_model)
            scores = [float(score) for score in self._cross_encoder.predict([(query, text) for text in texts])]
            logger.debug("Reranked candidates model=%s count=%d", self.config.cross_encoder_model, len(scores))
            return scores
        except Exception as exc:
            self._cross_error = type(exc).__name__
            logger.warning("Optional reranker unavailable (%s)", self._cross_error)
            return None

    def health(self) -> dict[str, object]:
        try:
            import sentence_transformers  # noqa: F401

            cached = _is_model_cached(self.config.embedding_model)
            embedding = {
                "available": cached, "model": self.config.embedding_model,
                "loaded": getattr(self.encoder, "_model", None) is not None,
            }
            if not cached:
                embedding["reason"] = "Embedding model is not present in the local cache."
        except Exception as exc:
            embedding = {
                "available": False, "model": self.config.embedding_model, "loaded": False,
                "reason": f"sentence-transformers is unavailable ({type(exc).__name__})",
            }
        ollama = self.generator.health() if hasattr(self.generator, "health") else {"available": True}
        try:
            import pymupdf  # noqa: F401

            pdf = True
        except Exception:
            pdf = False
        try:
            import pytesseract  # noqa: F401

            ocr_python = True
        except Exception:
            ocr_python = False
        try:
            import sentence_transformers  # noqa: F401

            reranker_available = bool(
                self.config.cross_encoder_model
                and _is_model_cached(self.config.cross_encoder_model)
            )
        except Exception:
            reranker_available = False
        configured_tesseract = self.config.tesseract_cmd
        tesseract_available = bool(
            (shutil.which(configured_tesseract) or Path(configured_tesseract).is_file())
            if configured_tesseract else shutil.which("tesseract")
        )
        return {
            "embeddings": embedding,
            "ollama": ollama,
            "pdf_extraction": pdf,
            "ocr": {
                "available": ocr_python and self.config.ocr_enabled and tesseract_available,
                "configured": tesseract_available,
                "enabled": self.config.ocr_enabled,
            },
            "reranker": {
                "configured": bool(self.config.cross_encoder_model),
                "available": reranker_available,
                "loaded": self._cross_encoder is not None,
                "error": self._cross_error,
            },
        }
