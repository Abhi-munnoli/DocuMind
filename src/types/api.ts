export type DocumentStatus = "queued" | "uploaded" | "processing" | "ready" | "failed" | string;

export interface DocumentRecord {
  id: string;
  filename: string;
  content_type?: string;
  size_bytes?: number;
  status: DocumentStatus;
  created_at?: string;
  updated_at?: string;
  page_count?: number;
  summary?: string;
  extracted_text?: string;
  pages?: { page: number; text: string }[];
  content?: string;
  error?: string;
}

export interface Citation {
  document_id: string;
  document_name: string;
  filename?: string;
  chunk_id?: string;
  page?: number;
  excerpt: string;
  quote?: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  created_at?: string;
}

export interface Conversation {
  id: string;
  title: string;
  created_at?: string;
  updated_at?: string;
}

export interface HealthResponse {
  status: string;
  version?: string;
  [key: string]: unknown;
}

export interface SystemMetrics {
  cpu_percent?: number;
  memory_percent?: number;
  disk_percent?: number;
  uptime_seconds?: number;
  active_jobs?: number;
  [key: string]: number | string | boolean | undefined;
}

export interface ModelRecord {
  name: string;
  status?: string;
  provider?: string;
  [key: string]: unknown;
}

export interface ChatQueryResponse {
  answer: string;
  conversation_id: string;
  citations?: Citation[];
}

export interface GeneratedDocumentText {
  summary?: string;
  comparison?: string;
  citations?: Citation[];
  generated_by?: string;
  abstained?: boolean;
}

export interface DeletionResponse {
  deleted: boolean;
  id: string;
  index_rebuilt?: boolean;
}

export interface IndexRebuildResponse {
  rebuilt: boolean;
  backend: string;
  chunks: number;
  message: string | null;
}
