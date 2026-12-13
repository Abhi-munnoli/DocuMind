from io import BytesIO
from pathlib import Path
import sys
import types

import numpy as np
import pytest

from documind.chunking import chunk_pages
from documind.config import Settings
from documind.extract import PageText, extract_document, validate_upload
from documind.indexing import PersistentVectorIndex
from documind.providers import EmbeddingUnavailable, SentenceTransformerEncoder
from documind.retrieval import bm25_scores


def test_default_cors_origins_accept_localhost_and_loopback_aliases(tmp_path, monkeypatch):
    monkeypatch.delenv("DOCUMIND_ALLOWED_ORIGINS", raising=False)
    monkeypatch.setenv("DOCUMIND_DATA_DIR", str(tmp_path))

    config = Settings.from_env()

    assert config.allowed_origins == (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    )


class TinyEncoder:
    def encode(self, texts: list[str]) -> np.ndarray:
        return np.array([[len(text), sum(map(ord, text)) % 101, 1] for text in texts], dtype=np.float32)


class MissingEncoder:
    def encode(self, texts: list[str]) -> np.ndarray:
        raise EmbeddingUnavailable("not installed")


def test_chunking_keeps_page_provenance_and_bounds():
    chunks = chunk_pages([PageText(2, "A sentence. " * 100), PageText(5, "Last page.")], 120, 20)
    assert chunks
    assert {chunk.page for chunk in chunks} == {2, 5}
    assert all(len(chunk.text) <= 120 for chunk in chunks)
    assert [chunk.ordinal for chunk in chunks] == list(range(len(chunks)))


def test_upload_validation_checks_extension_and_pdf_signature():
    assert validate_upload("report.TXT", b"valid text")[0] == "text/plain"
    with pytest.raises(ValueError, match="valid PDF"):
        validate_upload("report.pdf", b"not a pdf")
    with pytest.raises(ValueError, match="Only PDF"):
        validate_upload("script.exe", b"payload")


def test_docx_extraction_reads_paragraphs_and_tables():
    word = pytest.importorskip("docx")
    document = word.Document()
    document.add_paragraph("Paragraph evidence.")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Table"
    table.cell(0, 1).text = "evidence"
    buffer = BytesIO()
    document.save(buffer)
    content = buffer.getvalue()
    assert validate_upload("source.docx", content)[1] == ".docx"

    runtime = Path(__file__).resolve().parent / "_docx_runtime"
    runtime.mkdir(exist_ok=True)
    path = runtime / "source.docx"
    try:
        path.write_bytes(content)
        extracted = extract_document(path)
        assert len(extracted) == 1
        assert "Paragraph evidence." in extracted[0].text
        assert "Table | evidence" in extracted[0].text
    finally:
        path.unlink(missing_ok=True)
        runtime.rmdir()


def test_bm25_returns_only_matching_documents():
    scores = bm25_scores("molecular biology", ["Molecular biology findings", "A guide to cooking"])
    assert scores[0] > scores[1]
    assert scores[1] == 0


def test_vector_index_is_persisted_and_reloaded():
    runtime = Path(__file__).resolve().parent / "_index_runtime"
    if runtime.exists():
        import shutil

        shutil.rmtree(runtime)
    config = Settings(
        data_dir=runtime, database_url="sqlite://", max_upload_bytes=100, chunk_size=300,
        chunk_overlap=30, embedding_model="test", cross_encoder_model=None,
        ollama_url="http://localhost", ollama_model="test", ollama_timeout=1,
        tesseract_cmd=None, ocr_enabled=False, min_relevance=0.02,
        allowed_origins=("http://localhost",),
    )
    index = PersistentVectorIndex(TinyEncoder(), config)
    assert index.rebuild(["chunk-a", "chunk-b"], ["first", "second"])
    assert index.backend in {"faiss", "numpy"}
    reloaded = PersistentVectorIndex(TinyEncoder(), config)
    assert reloaded.backend == index.backend
    assert reloaded.search("first", 2)
    import shutil

    shutil.rmtree(runtime, ignore_errors=True)


def test_pdf_extraction_preserves_original_page_numbers(tmp_path):
    fitz = pytest.importorskip("pymupdf")
    path = tmp_path / "two-pages.pdf"
    document = fitz.open()
    first = document.new_page()
    first.insert_text((72, 72), "First page evidence.")
    second = document.new_page()
    second.insert_text((72, 72), "Second page evidence.")
    document.save(path)
    document.close()

    pages = extract_document(path, ocr_enabled=False)
    assert [(page.page, page.text) for page in pages] == [
        (1, "First page evidence."),
        (2, "Second page evidence."),
    ]


def test_large_pdf_processes_more_than_100_pages(tmp_path):
    fitz = pytest.importorskip("pymupdf")
    path = tmp_path / "large.pdf"
    document = fitz.open()
    for number in range(1, 102):
        document.new_page().insert_text((72, 72), f"Evidence from source page {number}.")
    document.save(path)
    document.close()

    pages = extract_document(path, ocr_enabled=False)
    assert len(pages) == 101
    assert pages[0] == PageText(1, "Evidence from source page 1.")
    assert pages[-1] == PageText(101, "Evidence from source page 101.")


def test_scanned_pdf_uses_ocr_for_pages_without_text(tmp_path, monkeypatch):
    from PIL import Image

    image_buffer = BytesIO()
    Image.new("RGB", (4, 4), "white").save(image_buffer, format="PNG")

    class Pixmap:
        def tobytes(self, _format):
            return image_buffer.getvalue()

    class Page:
        def get_text(self, _format):
            return ""

        def get_pixmap(self, **_kwargs):
            return Pixmap()

    class Pdf:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def __iter__(self):
            return iter([Page()])

    fake_pymupdf = types.ModuleType("pymupdf")
    fake_pymupdf.open = lambda _path: Pdf()
    fake_pymupdf.Matrix = lambda *_args: object()
    fake_tesseract = types.ModuleType("pytesseract")
    fake_tesseract.pytesseract = types.SimpleNamespace(tesseract_cmd=None)
    fake_tesseract.image_to_string = lambda _image: "OCR extracted page text."
    monkeypatch.setitem(sys.modules, "pymupdf", fake_pymupdf)
    monkeypatch.setitem(sys.modules, "pytesseract", fake_tesseract)
    path = tmp_path / "scanned.pdf"
    path.write_bytes(b"%PDF-test")

    pages = extract_document(path, tesseract_cmd="tesseract.exe", ocr_enabled=True)
    assert pages == [PageText(1, "OCR extracted page text.")]


def test_sentence_transformer_adapter_generates_normalized_local_vectors(monkeypatch):
    calls = {}

    class FakeSentenceTransformer:
        def __init__(self, model_name):
            calls["model"] = model_name

        def encode(self, texts, normalize_embeddings):
            calls["texts"] = texts
            calls["normalized"] = normalize_embeddings
            return [[3.0, 4.0] for _ in texts]

    fake_module = types.ModuleType("sentence_transformers")
    fake_module.SentenceTransformer = FakeSentenceTransformer
    monkeypatch.setitem(sys.modules, "sentence_transformers", fake_module)

    vectors = SentenceTransformerEncoder("local-test-model").encode(["one", "two"])
    assert calls == {"model": "local-test-model", "texts": ["one", "two"], "normalized": True}
    assert vectors.dtype == np.float32
    assert vectors.shape == (2, 2)


def test_faiss_index_persists_and_reloads_when_installed(tmp_path):
    pytest.importorskip("faiss")
    config = Settings(
        data_dir=tmp_path, database_url="sqlite://", max_upload_bytes=100, chunk_size=300,
        chunk_overlap=30, embedding_model="test", cross_encoder_model=None,
        ollama_url="http://localhost", ollama_model="test", ollama_timeout=1,
        tesseract_cmd=None, ocr_enabled=False, min_relevance=0.02,
        allowed_origins=("http://localhost",),
    )
    index = PersistentVectorIndex(TinyEncoder(), config)
    assert index.rebuild(["faiss-a", "faiss-b"], ["alpha evidence", "beta evidence"])
    assert index.backend == "faiss"
    restored = PersistentVectorIndex(TinyEncoder(), config)
    assert restored.backend == "faiss"
    assert restored._ids == ["faiss-a", "faiss-b"]
    assert len(restored.search("alpha", 1)) == 1


def test_faiss_index_handles_changed_embedding_dimension(tmp_path):
    pytest.importorskip("faiss")
    config = Settings(
        data_dir=tmp_path, database_url="sqlite://", max_upload_bytes=100, chunk_size=300,
        chunk_overlap=30, embedding_model="test", cross_encoder_model=None,
        ollama_url="http://localhost", ollama_model="test", ollama_timeout=1,
        tesseract_cmd=None, ocr_enabled=False, min_relevance=0.02,
        allowed_origins=("http://localhost",),
    )
    index = PersistentVectorIndex(TinyEncoder(), config)
    assert index.rebuild(["chunk-a"], ["stored text"])

    class ChangedDimensionEncoder:
        def encode(self, texts: list[str]) -> np.ndarray:
            return np.ones((len(texts), 4), dtype=np.float32)

    index.encoder = ChangedDimensionEncoder()
    assert index.search("query", 1) == {}


def test_faiss_index_ignores_metadata_with_a_different_chunk_count(tmp_path):
    pytest.importorskip("faiss")
    config = Settings(
        data_dir=tmp_path, database_url="sqlite://", max_upload_bytes=100, chunk_size=300,
        chunk_overlap=30, embedding_model="test", cross_encoder_model=None,
        ollama_url="http://localhost", ollama_model="test", ollama_timeout=1,
        tesseract_cmd=None, ocr_enabled=False, min_relevance=0.02,
        allowed_origins=("http://localhost",),
    )
    index = PersistentVectorIndex(TinyEncoder(), config)
    assert index.rebuild(["chunk-a", "chunk-b"], ["first", "second"])
    index.metadata_path.write_text('["chunk-a"]', encoding="utf-8")

    restored = PersistentVectorIndex(TinyEncoder(), config)
    assert restored.size == 0
    assert restored.search("first", 1) == {}


def test_hybrid_retrieval_uses_reranker_scores(tmp_path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from documind.database import Base
    from documind.models import Chunk, Document
    from documind.retrieval import HybridRetriever

    config = Settings(
        data_dir=tmp_path, database_url="sqlite://", max_upload_bytes=100, chunk_size=300,
        chunk_overlap=30, embedding_model="test", cross_encoder_model="test-reranker",
        ollama_url="http://localhost", ollama_model="test", ollama_timeout=1,
        tesseract_cmd=None, ocr_enabled=False, min_relevance=0.02,
        allowed_origins=("http://localhost",),
    )
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    text_by_id = {"a": "capital of France is Paris", "b": "capital of Australia is Canberra"}
    provider = types.SimpleNamespace(
        encoder=TinyEncoder(),
        rerank=lambda _query, texts: [10.0 if "Canberra" in text else 0.0 for text in texts],
    )
    index = PersistentVectorIndex(provider.encoder, config)
    assert index.rebuild(list(text_by_id), list(text_by_id.values()))
    retriever = HybridRetriever(index, provider, config)

    with Session(engine) as db:
        for document_id, filename in (("doc-a", "france.txt"), ("doc-b", "australia.txt")):
            document = Document(
                id=document_id, filename=filename, stored_name=f"{document_id}.txt",
                media_type="text/plain", size_bytes=20, status="ready",
            )
            document.chunks.append(Chunk(
                id=document_id[-1], ordinal=0, page=1, text=text_by_id[document_id[-1]],
            ))
            db.add(document)
        db.commit()
        results = retriever.search(db, "capital", top_k=2)

    assert [item.document.id for item in results] == ["doc-b", "doc-a"]
    engine.dispose()


def test_index_removes_deleted_vectors_even_when_encoder_is_unavailable():
    runtime = Path(__file__).resolve().parent / "_index_runtime"
    if runtime.exists():
        import shutil

        shutil.rmtree(runtime)
    config = Settings(
        data_dir=runtime, database_url="sqlite://", max_upload_bytes=100, chunk_size=300,
        chunk_overlap=30, embedding_model="test", cross_encoder_model=None,
        ollama_url="http://localhost", ollama_model="test", ollama_timeout=1,
        tesseract_cmd=None, ocr_enabled=False, min_relevance=0.02,
        allowed_origins=("http://localhost",),
    )
    index = PersistentVectorIndex(TinyEncoder(), config)
    assert index.rebuild(["keep", "remove"], ["first", "second"])
    index.encoder = MissingEncoder()
    assert not index.rebuild(["keep"], ["updated text"])
    reloaded = PersistentVectorIndex(TinyEncoder(), config)
    assert reloaded.size == 1
    assert "remove" not in reloaded._ids
    import shutil

    shutil.rmtree(runtime, ignore_errors=True)


def test_hybrid_reranking_does_not_compare_reranker_scores_with_unreranked_scores(tmp_path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from documind.database import Base
    from documind.models import Chunk, Document
    from documind.retrieval import HybridRetriever

    config = Settings(
        data_dir=tmp_path, database_url="sqlite://", max_upload_bytes=100, chunk_size=300,
        chunk_overlap=30, embedding_model="test", cross_encoder_model="test-reranker",
        ollama_url="http://localhost", ollama_model="test", ollama_timeout=1,
        tesseract_cmd=None, ocr_enabled=False, min_relevance=0.02,
        allowed_origins=("http://localhost",),
    )
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    class EmptyIndex:
        def search(self, _query, _top_k, allowed_ids=None):
            return {}

    class Reranker:
        def rerank(self, _query, texts):
            return [-1.0 if "200-500 GB" in text else -10.0 for text in texts]

    document = Document(
        id="doc-storage", filename="storage.txt", stored_name="storage.txt",
        media_type="text/plain", size_bytes=100, status="ready",
    )
    document.chunks.extend([
        Chunk(
            id="chunk-storage", ordinal=0, page=1,
            text="Storage requirement is 200-500 GB for user and booking data.",
        ),
        *[
            Chunk(
                id=f"chunk-{number}", ordinal=number, page=number + 1,
                text=f"Storage requirement covers unrelated architecture note {number}.",
            )
            for number in range(1, 8)
        ],
    ])
    with Session(engine) as db:
        db.add(document)
        db.commit()
        results = HybridRetriever(EmptyIndex(), Reranker(), config).search(
            db, "What is the storage requirement 200-500 GB?", top_k=2,
        )

    assert results
    assert results[0].chunk.id == "chunk-storage"
    engine.dispose()
