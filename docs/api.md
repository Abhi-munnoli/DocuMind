# API

The interactive OpenAPI specification is served at `/docs` by FastAPI (default: <http://localhost:8000/docs>); OpenAPI JSON is at `/openapi.json`.

Base path: `/api`. The frontend uses this service for every operation. Exact request/response schemas are generated from the backend Pydantic models.

## Health and monitoring

- `GET /api/health`
- `GET /api/system/metrics`
- `GET /api/system/models`

## Documents and indexing

- `POST /api/documents/upload` (also accepted at `POST /api/documents`) — multipart upload of PDF, DOCX, or TXT; the single-file field is `file`, multi-file field is `files`.
- `GET /api/documents` — list library entries.
- `GET /api/documents/{document_id}` — document metadata/details.
- `DELETE /api/documents/{document_id}` — remove source and related records/index entries.
- `POST /api/documents/{document_id}/process` — request/retry indexing.
- `GET /api/documents/{document_id}/status` — processing state.
- `POST /api/index/rebuild` — rebuild local retrieval indexes.

## Assistant

- `POST /api/chat/query` — answer from retrieved evidence with validated document/page citations or abstain.
- `GET /api/chat/conversations` and `GET /api/chat/conversations/{conversation_id}` — conversation history.
- `DELETE /api/chat/conversations/{conversation_id}` — delete a conversation.
- `POST /api/documents/summarize` — summarize selected document(s).
- `POST /api/documents/compare` — compare selected documents.

All document IDs and citations refer to application-generated metadata, not client-supplied paths or page numbers.
