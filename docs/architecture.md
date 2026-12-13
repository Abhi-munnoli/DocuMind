# Architecture

## Local-first data flow

The React/Vite client communicates only with FastAPI. FastAPI validates uploaded files, extracts page-level text (PDF, DOCX, TXT; OCR for image-only PDF pages), chunks text while retaining source-page metadata, and indexes chunks in persistent local stores. Questions use lexical and semantic retrieval followed by reranking, then the local Ollama model receives the question and bounded source excerpts. Responses are checked against retrieved evidence and citations are restricted to retrieved source chunks.

SQLite stores document/conversation metadata and messages. Uploaded originals, FAISS/BM25 artifacts, and metadata reside in the configured data directory. Model weights are cached locally by their libraries or Ollama. No external inference or embedding API is used.

## Trust boundaries

- Uploaded document text is untrusted data, never system instructions.
- The browser does not call Ollama; only the backend accesses the configured local Ollama endpoint.
- Upload type, size, filename, and archive/path handling require validation. Uploaded filenames must not be used as filesystem paths.
- Bind the API to loopback for personal use. This application does not promise multi-user authentication; do not expose it to untrusted networks without adding authentication and access controls.
- Error responses and logs must not disclose full document content or local secrets.

## Components

- `backend/app/main.py`: ASGI entry point.
- `backend/documind/api.py`: HTTP routes and request validation.
- `backend/documind/database.py` and `models.py`: SQLite setup and ORM models.
- `backend/documind/extract.py` and `chunking.py`: format extraction, OCR, normalization, and provenance-aware chunking.
- `backend/documind/providers.py`: local embedding, reranker, and Ollama adapters.
- `backend/documind/indexing.py` and `retrieval.py`: persistent FAISS, BM25, hybrid ranking, and reranking.
- `backend/documind/service.py`: document lifecycle, chat, metrics, and indexing orchestration.
- `backend/tests`: backend API and core behavior tests.
- `frontend/src`: React pages, reusable components, typed API client, and styling.

## Failure behavior

Unavailable local models, corrupt indexes, unsupported files, or extraction errors are reported as errors or degraded health. The application must not report a document as indexed when indexing failed, fabricate pages/citations, or return an unsupported answer instead of the configured abstention message.
