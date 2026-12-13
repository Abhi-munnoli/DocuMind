import type {
  ChatMessage,
  ChatQueryResponse,
  Conversation,
  DocumentRecord,
  DeletionResponse,
  GeneratedDocumentText,
  HealthResponse,
  IndexRebuildResponse,
  ModelRecord,
  SystemMetrics,
} from "../types/api";

const configuredBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000").replace(/\/+$/, "");
export function getApiBaseUrl(): string {
  return (localStorage.getItem("documind-api-url") || configuredBaseUrl).replace(/\/+$/, "");
}

export class ApiError extends Error {
  constructor(message: string, public readonly status?: number) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${getApiBaseUrl()}${path}`, {
      ...init,
      headers: { Accept: "application/json", ...init?.headers },
    });
  } catch {
    throw new ApiError(`Cannot reach the DocuMind API at ${getApiBaseUrl()}. Check the server and API URL.`);
  }
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      message = typeof body.detail === "string" ? body.detail : typeof body.message === "string" ? body.message : message;
    } catch { /* use HTTP status when the server response is not JSON */ }
    throw new ApiError(message, response.status);
  }
  if (response.status === 204) return undefined as T;
  const body = await response.text();
  if (!body) return undefined as T;
  try { return JSON.parse(body) as T; }
  catch { throw new ApiError("The API returned an invalid JSON response.", response.status); }
}

function listFrom<T>(value: T[] | { items: T[] }): T[] {
  return Array.isArray(value) ? value : value.items;
}

export const api = {
  health: () => request<HealthResponse>("/api/health"),
  metrics: () => request<SystemMetrics>("/api/system/metrics"),
  models: async () => listFrom(await request<ModelRecord[] | { items: ModelRecord[] }>("/api/system/models")),
  documents: async () => listFrom(await request<DocumentRecord[] | { items: DocumentRecord[] }>("/api/documents")),
  document: (id: string) => request<DocumentRecord>(`/api/documents/${encodeURIComponent(id)}`),
  deleteDocument: (id: string) => request<DeletionResponse>(`/api/documents/${encodeURIComponent(id)}`, { method: "DELETE" }),
  processDocument: (id: string) =>
    request<DocumentRecord>(`/api/documents/${encodeURIComponent(id)}/process`, { method: "POST" }),
  documentStatus: (id: string) => request<{ status: string; error?: string }>(`/api/documents/${encodeURIComponent(id)}/status`),
  uploadDocument: (file: File, onProgress: (progress: number) => void) =>
    new Promise<DocumentRecord>((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", `${getApiBaseUrl()}/api/documents`);
      xhr.setRequestHeader("Accept", "application/json");
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100));
      };
      xhr.onerror = () => reject(new ApiError(`Cannot reach the DocuMind API at ${getApiBaseUrl()}.`));
      xhr.onload = () => {
        if (xhr.status < 200 || xhr.status >= 300) {
          let message = `Upload failed (${xhr.status})`;
          try {
            const body = JSON.parse(xhr.responseText);
            if (typeof body.detail === "string") message = body.detail;
          } catch { /* use HTTP status */ }
          reject(new ApiError(message, xhr.status));
          return;
        }
        try { resolve(JSON.parse(xhr.responseText) as DocumentRecord); }
        catch { reject(new ApiError("The API returned an invalid upload response.")); }
      };
      const data = new FormData();
      data.append("file", file);
      xhr.send(data);
    }),
  chat: (question: string, conversationId?: string) =>
    request<ChatQueryResponse>("/api/chat/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, conversation_id: conversationId }),
    }),
  createConversation: () =>
    request<Conversation>("/api/conversations", { method: "POST" }),
  deleteConversation: (id: string) =>
    request<DeletionResponse>(`/api/chat/conversations/${encodeURIComponent(id)}`, { method: "DELETE" }),
  conversations: async () =>
    listFrom(await request<Conversation[] | { items: Conversation[] }>("/api/chat/conversations")),
  conversation: async (id: string) =>
    listFrom(await request<ChatMessage[] | { items: ChatMessage[] }>(`/api/chat/conversations/${encodeURIComponent(id)}`)),
  summarize: (documentId: string) =>
    request<GeneratedDocumentText>("/api/documents/summarize", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document_id: documentId }),
    }),
  compare: (documentIds: string[]) =>
    request<GeneratedDocumentText>("/api/documents/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document_ids: documentIds }),
    }),
  rebuildIndex: () => request<IndexRebuildResponse>("/api/index/rebuild", { method: "POST" }),
};
