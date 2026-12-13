from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_environment() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=False)
    except ImportError:
        return


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    database_url: str
    max_upload_bytes: int
    chunk_size: int
    chunk_overlap: int
    embedding_model: str
    cross_encoder_model: str | None
    ollama_url: str
    ollama_model: str
    ollama_timeout: float
    tesseract_cmd: str | None
    ocr_enabled: bool
    min_relevance: float
    allowed_origins: tuple[str, ...]

    @classmethod
    def from_env(cls) -> "Settings":
        _load_environment()
        root = Path(os.getenv("DOCUMIND_DATA_DIR", str(Path(__file__).resolve().parents[2] / "storage"))).expanduser().resolve()
        return cls(
            data_dir=root,
            database_url=os.getenv("DOCUMIND_DATABASE_URL", f"sqlite:///{(root / 'documind.db').as_posix()}"),
            max_upload_bytes=max(1, int(os.getenv("DOCUMIND_MAX_UPLOAD_BYTES", str(int(os.getenv("DOCUMIND_MAX_UPLOAD_MB", "25")) * 1024 * 1024)))),
            chunk_size=max(100, int(os.getenv("DOCUMIND_CHUNK_SIZE", "900"))),
            chunk_overlap=max(0, int(os.getenv("DOCUMIND_CHUNK_OVERLAP", "120"))),
            embedding_model=os.getenv("DOCUMIND_EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"),
            cross_encoder_model=os.getenv(
                "DOCUMIND_CROSS_ENCODER_MODEL",
                os.getenv("DOCUMIND_RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"),
            ) or None,
            ollama_url=os.getenv("OLLAMA_URL", os.getenv("DOCUMIND_OLLAMA_BASE_URL", "http://localhost:11434")),
            ollama_model=os.getenv("OLLAMA_MODEL", os.getenv("DOCUMIND_OLLAMA_MODEL", "llama3.2:3b")),
            ollama_timeout=max(1.0, float(os.getenv("OLLAMA_TIMEOUT", "90"))),
            tesseract_cmd=os.getenv("TESSERACT_CMD", os.getenv("DOCUMIND_TESSERACT_CMD")) or None,
            ocr_enabled=os.getenv("DOCUMIND_OCR_ENABLED", "true").strip().casefold() not in ("0", "false", "no", "off"),
            min_relevance=max(0.0, min(1.0, float(os.getenv("DOCUMIND_MIN_RELEVANCE", "0.025")))),
            allowed_origins=tuple(origin.strip() for origin in os.getenv(
                "DOCUMIND_ALLOWED_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080",
            ).split(",") if origin.strip()),
        )

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "documents"

    @property
    def indexes_dir(self) -> Path:
        return self.data_dir / "indexes"

    def ensure_directories(self) -> None:
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.indexes_dir.mkdir(parents=True, exist_ok=True)
        if self.database_url.startswith("sqlite:///"):
            database_path = Path(self.database_url.removeprefix("sqlite:///"))
            if not database_path.is_absolute():
                database_path = Path.cwd() / database_path
            database_path.parent.mkdir(parents=True, exist_ok=True)


settings = Settings.from_env()
