from __future__ import annotations

import logging
import re
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from . import __version__
from .config import Settings, settings
from .database import Base, make_engine
from .extract import validate_upload
from .models import Chunk, Conversation, Document, Message
from .providers import LocalProviders
from .schemas import AskRequest, CompareRequest, SummaryRequest
from .service import DocuMindService

logger = logging.getLogger("documind.api")


def _document_response(document: Document) -> dict[str, Any]:
    return {
        "id": document.id, "filename": document.filename, "media_type": document.media_type,
        "content_type": document.media_type, "size_bytes": document.size_bytes, "status": document.status,
        "page_count": document.page_count, "error": document.error, "created_at": document.created_at,
        "updated_at": document.updated_at,
    }


def create_app(config: Settings = settings, providers: LocalProviders | None = None, db_engine=None) -> FastAPI:
    config.ensure_directories()
    engine = db_engine or make_engine(config.database_url)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    local_providers = providers or LocalProviders(config)
    service = DocuMindService(config, local_providers)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        Base.metadata.create_all(bind=engine)
        yield
        engine.dispose()

    app = FastAPI(title="DocuMind API", version=__version__, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(config.allowed_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.service = service
    app.state.engine = engine
    app.state.session_factory = factory

    def get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    @app.get("/health")
    @app.get("/api/health")
    def health():
        db_ok = True
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except Exception as exc:
            logger.warning("Health database check failed (%s)", type(exc).__name__)
            db_ok = False
        model_status = local_providers.health()
        optional_ok = bool(
            model_status["pdf_extraction"]
            and model_status["embeddings"].get("available")
            and model_status["ollama"].get("available")
            and model_status["ollama"].get("model_installed", True)
            and (
                not model_status["reranker"].get("configured")
                or model_status["reranker"].get("available")
            )
            and (
                not model_status["ocr"].get("enabled")
                or model_status["ocr"].get("available")
            )
        )
        return {
            "status": "healthy" if db_ok and optional_ok else "degraded",
            "version": __version__,
            "database": {"available": db_ok},
            "components": model_status,
        }

    @app.get("/health/ready")
    def readiness():
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return {"ready": True, "database": "available"}
        except Exception as exc:
            logger.warning("Readiness database check failed (%s)", type(exc).__name__)
            raise HTTPException(status_code=503, detail={"ready": False, "database": "unavailable"})

    @app.get("/health/models")
    @app.get("/api/system/models")
    def model_health():
        details = local_providers.health()
        result = []
        for key, detail in details.items():
            if not isinstance(detail, dict):
                continue
            available = bool(detail.get("available")) and bool(detail.get("model_installed", True))
            result.append({
                "name": detail.get("model", key),
                "provider": key,
                "status": "available" if available else "unavailable",
                **detail,
            })
        return result

    @app.get("/metrics")
    @app.get("/api/system/metrics")
    def metrics():
        try:
            import psutil

            process = psutil.Process()
            disk = psutil.disk_usage(str(config.data_dir))
            memory = psutil.virtual_memory()
            resources = {
                "available": True,
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "memory_percent": memory.percent,
                "process_cpu_percent": process.cpu_percent(interval=None),
                "process_memory_percent": process.memory_percent(),
                "memory_rss_bytes": process.memory_info().rss,
                "memory_available_bytes": memory.available,
                "memory_total_bytes": memory.total,
                "disk_percent": disk.percent,
                "disk_free_bytes": disk.free,
                "disk_total_bytes": disk.total,
            }
        except ImportError:
            resources = {}
        snapshot = service.metrics.snapshot()
        return {
            "active_jobs": snapshot["active_jobs"],
            "uptime_seconds": snapshot["uptime_seconds"],
            "index_backend": service.index.backend,
            "indexed_chunks": service.index.size,
            "resource_metrics_available": bool(resources),
            **{f"{key}_total": value for key, value in snapshot["counts"].items()},
            **{f"{key}_duration_seconds_total": value for key, value in snapshot["duration_seconds_total"].items()},
            **resources,
        }

    @app.post("/api/documents/upload", status_code=status.HTTP_202_ACCEPTED)
    @app.post("/api/documents", status_code=status.HTTP_202_ACCEPTED)
    async def upload_documents(
        background_tasks: BackgroundTasks,
        files: list[UploadFile] | None = File(None),
        file: UploadFile | None = File(None),
        db: Session = Depends(get_db),
    ):
        uploads = files or ([file] if file is not None else [])
        if not uploads:
            raise HTTPException(status_code=400, detail="Upload at least one file.")
        if len(uploads) > 10:
            raise HTTPException(status_code=413, detail="At most 10 files may be uploaded at once.")
        stored: list[Document] = []
        max_bytes = config.max_upload_bytes
        total_bytes = 0
        try:
            for upload in uploads:
                raw = await upload.read(max_bytes + 1)
                total_bytes += len(raw)
                if total_bytes > max_bytes:
                    raise HTTPException(status_code=413, detail=f"Upload exceeds the {max_bytes} byte total upload limit.")
                original_name = (upload.filename or "document").replace("\\", "/").split("/")[-1]
                if not original_name or original_name in (".", ".."):
                    raise HTTPException(status_code=400, detail="A valid filename is required.")
                try:
                    media_type, extension = validate_upload(original_name, raw)
                except ValueError as exc:
                    raise HTTPException(status_code=400, detail=str(exc)) from exc
                safe_name = re.sub(r"[\x00-\x1f\x7f\[\]]", "", original_name).strip()[:255] or f"document{extension}"
                document_id = str(uuid.uuid4())
                stored_name = f"{document_id}{extension}"
                target = (config.uploads_dir / stored_name).resolve()
                if target.parent != config.uploads_dir.resolve():
                    raise HTTPException(status_code=400, detail="Invalid upload filename.")
                target.write_bytes(raw)
                document = Document(
                    id=document_id, filename=safe_name, stored_name=stored_name, media_type=media_type,
                    size_bytes=len(raw), status="queued",
                )
                db.add(document)
                stored.append(document)
            db.commit()
        except Exception:
            db.rollback()
            for document in stored:
                (config.uploads_dir / document.stored_name).unlink(missing_ok=True)
            raise
        for document in stored:
            background_tasks.add_task(_process_in_background, factory, service, document.id)
        service.metrics.record("uploads", None)
        if len(stored) == 1:
            return _document_response(stored[0])
        return {"documents": [_document_response(item) for item in stored]}

    @app.get("/api/documents")
    def list_documents(db: Session = Depends(get_db)):
        docs = db.scalars(select(Document).order_by(Document.created_at.desc())).all()
        return [_document_response(item) for item in docs]

    @app.get("/api/documents/{document_id}")
    def get_document(document_id: str, db: Session = Depends(get_db)):
        document = db.get(Document, document_id)
        if document is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        response = _document_response(document)
        chunks = db.scalars(select(Chunk).where(Chunk.document_id == document_id).order_by(Chunk.ordinal)).all()
        extracted_text = _join_chunk_text(chunks, config.chunk_overlap)
        page_numbers = dict.fromkeys(chunk.page for chunk in chunks)
        pages = [
            {
                "page": page_number,
                "text": _join_chunk_text(
                    [chunk for chunk in chunks if chunk.page == page_number],
                    config.chunk_overlap,
                ),
            }
            for page_number in page_numbers
        ]
        response.update({
            "extracted_text": extracted_text,
            "content": extracted_text,
            "pages": pages,
            "summary": None,
        })
        return response

    @app.post("/api/documents/{document_id}/reprocess", status_code=202)
    @app.post("/api/documents/{document_id}/process", status_code=202)
    def reprocess_document(document_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
        document = db.get(Document, document_id)
        if document is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        document.status, document.error = "queued", None
        db.commit()
        background_tasks.add_task(_process_in_background, factory, service, document.id)
        return {"id": document.id, "status": document.status}

    @app.get("/api/documents/{document_id}/status")
    def document_status(document_id: str, db: Session = Depends(get_db)):
        document = db.get(Document, document_id)
        if document is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        return {"status": document.status, "error": document.error}

    @app.delete("/api/documents/{document_id}")
    def delete_document(document_id: str, db: Session = Depends(get_db)):
        document = db.get(Document, document_id)
        if document is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        stored_name = document.stored_name
        db.delete(document)
        db.commit()
        service.delete_upload(stored_name)
        indexed = service.rebuild_index(db)
        service.metrics.record("documents_deleted")
        return {"deleted": True, "id": document_id, "index_rebuilt": indexed}

    @app.post("/api/index/rebuild")
    def rebuild_index(db: Session = Depends(get_db)):
        indexed = service.rebuild_index(db)
        return {
            "rebuilt": indexed, "backend": service.index.backend, "chunks": service.index.size,
            "message": None if indexed else "Embeddings unavailable; lexical retrieval remains enabled.",
        }

    @app.post("/api/chat")
    @app.post("/api/chat/query")
    def ask(request: AskRequest, db: Session = Depends(get_db)):
        question = request.question.strip()
        if not question:
            raise HTTPException(status_code=422, detail="Question cannot be blank.")
        if request.document_ids:
            found = set(db.scalars(select(Document.id).where(Document.id.in_(request.document_ids))).all())
            missing = set(request.document_ids) - found
            if missing:
                raise HTTPException(status_code=404, detail="One or more documents were not found.")
        try:
            result = service.answer(
                db, question, conversation_id=request.conversation_id,
                document_ids=request.document_ids, top_k=request.top_k,
            )
            result["citations"] = _client_citations(result["citations"])
            return result
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/conversations")
    def create_conversation(db: Session = Depends(get_db)):
        conversation = Conversation(id=str(uuid.uuid4()), title="New conversation")
        db.add(conversation)
        db.commit()
        return {"id": conversation.id, "title": conversation.title, "created_at": conversation.created_at}

    @app.get("/api/conversations")
    def list_conversations(db: Session = Depends(get_db)):
        conversations = db.scalars(select(Conversation).order_by(Conversation.created_at.desc())).all()
        return [{"id": item.id, "title": item.title, "created_at": item.created_at} for item in conversations]

    @app.get("/api/chat/conversations")
    def list_chat_conversations(db: Session = Depends(get_db)):
        conversations = db.scalars(select(Conversation).order_by(Conversation.created_at.desc())).all()
        return [{"id": item.id, "title": item.title, "created_at": item.created_at} for item in conversations]

    @app.get("/api/conversations/{conversation_id}")
    @app.get("/api/chat/conversations/{conversation_id}")
    def get_conversation(conversation_id: str, db: Session = Depends(get_db)):
        conversation = db.get(Conversation, conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found.")
        messages = db.scalars(select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at, Message.id)).all()
        return [
                {"id": message.id, "role": message.role, "content": message.content,
                 "citations": _client_citations(_parse_citations(message.citations_json)), "created_at": message.created_at,
                 "conversation_id": conversation.id}
                for message in messages
            ]

    @app.post("/api/summaries")
    @app.post("/api/documents/summarize")
    def summarize(request: SummaryRequest, db: Session = Depends(get_db)):
        document = db.get(Document, request.document_id)
        if document is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        try:
            result = service.summary(db, document, request.max_words)
            result["citations"] = _client_citations(result["citations"])
            return {"document_id": document.id, **result}
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/compare")
    @app.post("/api/documents/compare")
    def compare(request: CompareRequest, db: Session = Depends(get_db)):
        if len(set(request.document_ids)) != len(request.document_ids):
            raise HTTPException(status_code=422, detail="Document IDs must be unique.")
        documents = list(db.scalars(select(Document).where(Document.id.in_(request.document_ids))).all())
        if len(documents) != len(request.document_ids):
            raise HTTPException(status_code=404, detail="One or more documents were not found.")
        if any(document.status != "ready" for document in documents):
            raise HTTPException(status_code=409, detail="All documents must finish processing before comparison.")
        result = service.compare(db, documents, request.question)
        result["citations"] = _client_citations(result["citations"])
        return result

    @app.delete("/api/chat/conversations/{conversation_id}")
    def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
        conversation = db.get(Conversation, conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found.")
        db.delete(conversation)
        db.commit()
        return {"deleted": True, "id": conversation_id}

    return app


def _process_in_background(factory, service: DocuMindService, document_id: str) -> None:
    db = factory()
    service.metrics.job_started()
    try:
        service.process_document(db, document_id)
    finally:
        db.close()
        service.metrics.job_finished()


def _parse_citations(value: str) -> list:
    import json

    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else []
    except (ValueError, TypeError):
        return []


def _client_citations(citations: list) -> list:
    return [
        {**item, "document_name": item.get("filename", ""), "excerpt": item.get("quote", "")}
        for item in citations if isinstance(item, dict)
    ]


def _join_chunk_text(chunks: list[Chunk], overlap: int) -> str:
    if not chunks:
        return ""
    result = chunks[0].text
    previous_page = chunks[0].page
    for chunk in chunks[1:]:
        if chunk.page != previous_page:
            result += "\n\n" + chunk.text
        else:
            shared = min(overlap, len(result), len(chunk.text))
            while shared and result[-shared:] != chunk.text[:shared]:
                shared -= 1
            result += chunk.text[shared:]
        previous_page = chunk.page
    return result
