from __future__ import annotations

import json
import logging
import threading
from pathlib import Path

import numpy as np

from .config import Settings, settings
from .providers import EmbeddingUnavailable, Encoder

logger = logging.getLogger("documind.index")


class PersistentVectorIndex:
    def __init__(self, encoder: Encoder, config: Settings = settings):
        self.encoder = encoder
        self.directory = config.indexes_dir
        self.directory.mkdir(parents=True, exist_ok=True)
        self.faiss_path = self.directory / "chunks.faiss"
        self.vectors_path = self.directory / "chunks.npz"
        self.metadata_path = self.directory / "chunks.json"
        self._lock = threading.RLock()
        self._vectors = np.empty((0, 0), dtype=np.float32)
        self._ids: list[str] = []
        self._faiss = None
        self._backend = "unavailable"
        self._load()

    def _load(self) -> None:
        with self._lock:
            if self.metadata_path.exists():
                try:
                    self._ids = json.loads(self.metadata_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    self._ids = []
            try:
                import faiss

                if self.faiss_path.exists() and self._ids:
                    index = faiss.read_index(str(self.faiss_path))
                    if index.ntotal == len(self._ids):
                        self._faiss = index
                        self._backend = "faiss"
                        logger.info(
                            "Loaded persisted vector index backend=%s chunks=%d dimension=%d",
                            self._backend, len(self._ids), index.d,
                        )
                        return
                    logger.warning("Persisted FAISS index and chunk metadata have different sizes")
            except ImportError:
                pass
            except Exception:
                logger.warning("Persisted FAISS index could not be loaded; it will be rebuilt")
            try:
                if self.vectors_path.exists():
                    with np.load(self.vectors_path, allow_pickle=False) as archive:
                        self._vectors = np.asarray(archive["vectors"], dtype=np.float32)
                    if len(self._vectors) == len(self._ids):
                        self._backend = "numpy"
                        dimension = self._vectors.shape[1] if self._vectors.ndim == 2 else 0
                        logger.info(
                            "Loaded persisted vector index backend=%s chunks=%d dimension=%d",
                            self._backend, len(self._ids), dimension,
                        )
                        return
            except (OSError, ValueError, KeyError):
                pass
            self._vectors = np.empty((0, 0), dtype=np.float32)
            self._ids = []
            self._backend = "unavailable"
            logger.info("No usable persisted vector index found")

    @property
    def backend(self) -> str:
        return self._backend

    @property
    def size(self) -> int:
        return len(self._ids)

    def rebuild(self, chunk_ids: list[str], texts: list[str]) -> bool:
        if len(chunk_ids) != len(texts):
            raise ValueError("chunk_ids and texts must have the same length")
        with self._lock:
            if not texts:
                self._ids = []
                self._vectors = np.empty((0, 0), dtype=np.float32)
                self._faiss = None
                self._backend = "unavailable"
                for path in (self.faiss_path, self.vectors_path):
                    path.unlink(missing_ok=True)
                self.metadata_path.write_text("[]", encoding="utf-8")
                logger.info("Rebuilt empty vector index backend=%s chunks=0", self._backend)
                return True
            try:
                vectors = np.asarray(self.encoder.encode(texts), dtype=np.float32)
                if vectors.ndim != 2 or vectors.shape[0] != len(texts):
                    raise ValueError("encoder returned an invalid vector shape")
                norms = np.linalg.norm(vectors, axis=1, keepdims=True)
                vectors = vectors / np.maximum(norms, 1e-12)
            except (EmbeddingUnavailable, ImportError) as exc:
                logger.info("Vector index unavailable (%s)", type(exc).__name__)
                self.retain_ids(set(chunk_ids))
                return False
            self._ids = list(chunk_ids)
            self._vectors = vectors
            self._faiss = None
            try:
                import faiss

                index = faiss.IndexFlatIP(vectors.shape[1])
                index.add(vectors)
                faiss.write_index(index, str(self.faiss_path))
                self._faiss = index
                self._backend = "faiss"
                self.vectors_path.unlink(missing_ok=True)
            except ImportError:
                self._write_numpy(vectors)
                self._backend = "numpy"
            self.metadata_path.write_text(json.dumps(self._ids), encoding="utf-8")
            logger.info(
                "Rebuilt vector index backend=%s chunks=%d dimension=%d",
                self._backend, len(self._ids), vectors.shape[1],
            )
            return True

    def retain_ids(self, allowed_ids: set[str]) -> None:
        """Remove deleted chunk vectors without requiring the embedding model."""
        with self._lock:
            kept_positions = [index for index, chunk_id in enumerate(self._ids) if chunk_id in allowed_ids]
            kept_ids = [self._ids[index] for index in kept_positions]
            vectors = self._vectors
            if self._faiss is not None:
                try:
                    vectors = np.asarray(
                        [self._faiss.reconstruct(index) for index in kept_positions], dtype=np.float32,
                    )
                    if vectors.size == 0:
                        vectors = np.empty((0, 0), dtype=np.float32)
                except Exception:
                    vectors = np.empty((0, 0), dtype=np.float32)
                    kept_ids = []
            elif vectors.size:
                vectors = vectors[kept_positions]
            self._ids = kept_ids
            self._vectors = vectors
            self._faiss = None
            if vectors.size and len(vectors) == len(kept_ids):
                try:
                    import faiss

                    replacement = faiss.IndexFlatIP(vectors.shape[1])
                    replacement.add(vectors)
                    faiss.write_index(replacement, str(self.faiss_path))
                    self._faiss = replacement
                    self._backend = "faiss"
                    self.vectors_path.unlink(missing_ok=True)
                except ImportError:
                    self._write_numpy(vectors)
                    self._backend = "numpy"
            else:
                self._backend = "unavailable"
                self._vectors = np.empty((0, 0), dtype=np.float32)
                self.faiss_path.unlink(missing_ok=True)
                self.vectors_path.unlink(missing_ok=True)
            self.metadata_path.write_text(json.dumps(self._ids), encoding="utf-8")

    def _write_numpy(self, vectors: np.ndarray) -> None:
        with self.vectors_path.open("wb") as stream:
            np.savez_compressed(stream, vectors=vectors)

    def search(self, query: str, top_k: int, allowed_ids: set[str] | None = None) -> dict[str, float]:
        with self._lock:
            if not self._ids:
                return {}
            try:
                vector = np.asarray(self.encoder.encode([query]), dtype=np.float32)
                if vector.ndim != 2 or vector.shape[0] != 1:
                    return {}
                norm = np.linalg.norm(vector, axis=1, keepdims=True)
                vector = vector / np.maximum(norm, 1e-12)
            except (EmbeddingUnavailable, ImportError):
                return {}
            if self._faiss is not None:
                if self._faiss.d != vector.shape[1]:
                    logger.warning(
                        "Query embedding dimension mismatch persisted=%d query=%d",
                        self._faiss.d, vector.shape[1],
                    )
                    return {}
                scores, positions = self._faiss.search(vector, len(self._ids) if allowed_ids else min(top_k, len(self._ids)))
                results = {
                    self._ids[int(position)]: float(score)
                    for score, position in zip(scores[0], positions[0])
                    if position >= 0 and (allowed_ids is None or self._ids[int(position)] in allowed_ids)
                }
                return dict(list(results.items())[:top_k])
            if self._vectors.size == 0 or self._vectors.shape[1] != vector.shape[1]:
                if self._vectors.size:
                    logger.warning(
                        "Query embedding dimension mismatch persisted=%d query=%d",
                        self._vectors.shape[1], vector.shape[1],
                    )
                return {}
            scores = self._vectors @ vector[0]
            positions = np.argsort(scores)[::-1]
            if allowed_ids is not None:
                positions = [position for position in positions if self._ids[int(position)] in allowed_ids]
            positions = positions[:top_k]
            return {self._ids[int(position)]: float(scores[position]) for position in positions}
