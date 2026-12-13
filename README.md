# DocuMind frontend

React, Vite, TypeScript, Tailwind CSS v4, and Lucide-based UI. The app is isolated in `frontend/`.

## Run

```sh
npm install
npm run dev
npm test
npm run build
```

Set `VITE_API_BASE_URL` to the backend origin before starting/building (default `http://localhost:8000`). The Settings screen can override it for this browser; the override is saved in `localStorage` as `documind-api-url`. Saving a new URL refreshes documents and system status. The FastAPI server must allow the frontend origin via CORS. All displayed documents, health values, models, and metrics come from API responses; unavailable data is shown as unavailable rather than replaced with sample values. System health and metrics refresh every 10 seconds, and queued document processing status is polled until complete.

## API contract expected by this UI

All paths below are relative to the configured API base URL. JSON endpoints use JSON request bodies and return JSON unless noted. Non-2xx errors should preferably use `{"detail":"Readable error"}` (FastAPI's standard error shape is supported). Collection responses may be either a JSON array or `{"items":[...]}`.

| Method and path | Request | Expected response |
|---|---|---|
| `GET /api/health` | — | `{"status":"healthy","version":"optional string"}` |
| `GET /api/system/metrics` | — | Object of reported metric keys; recognized optional keys include `cpu_percent`, `memory_percent`, `disk_percent`, `uptime_seconds`, `active_jobs`. Other numeric/string/boolean metrics are rendered as returned. |
| `GET /api/system/models` | — | Array or `{"items":[]}` of `{"name":"string","status":"optional string","provider":"optional string"}` |
| `GET /api/documents` | — | Array or `{"items":[]}` of document objects below |
| `POST /api/documents` | `multipart/form-data`, file field named `file` | Created document object; upload progress is tracked from the browser's upload event |
| `GET /api/documents/{id}` | — | Document object; optional extracted viewer body in `extracted_text`, `content`, or `summary` |
| `DELETE /api/documents/{id}` | — | Any successful response, including `204 No Content` |
| `POST /api/documents/{id}/process` | — | Any successful JSON or empty response |
| `GET /api/documents/{id}/status` | — | `{"status":"processing|ready|failed","error":"optional string"}` |
| `POST /api/chat/query` | `{"question":"...","conversation_id":"optional id"}` | `{"answer":"...","conversation_id":"id","citations":[...]}` |
| `POST /api/conversations` | — | `{"id":"string","title":"string","created_at":"ISO date"}` |
| `GET /api/chat/conversations` | — | Array or `{"items":[]}` of `{"id":"string","title":"string","created_at":"optional ISO date"}` |
| `GET /api/chat/conversations/{id}` | — | Array or `{"items":[]}` of chat messages: `{"id":"string","role":"user|assistant","content":"string","created_at":"optional ISO date","citations":"optional array"}` |
| `DELETE /api/chat/conversations/{id}` | — | Any successful response |
| `POST /api/documents/summarize` | `{"document_id":"id"}` | `{"document_id":"id","summary":"string","citations":[],"generated_by":"string"}` |
| `POST /api/documents/compare` | `{"document_ids":["id1","id2"]}` | `{"comparison":"string","citations":[],"abstained":true}` |
| `POST /api/index/rebuild` | — | Optional `{"message":"string","status":"string"}`; a successful empty response is also accepted |

Document objects require `id`, `filename`, and `status`; supported optional keys are `media_type`, `content_type`, `size_bytes`, `created_at`, `updated_at`, `page_count`, `summary`, `extracted_text`, `content`, `pages` (`[{page,text}]`), and `error`. Citation objects include `document_id`, `document_name`, `excerpt`, `filename`, `quote`, `chunk_id`, and numeric `page`. Citations returned by chat, summaries, and comparison open the document viewer at the cited page when supplied.
