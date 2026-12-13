import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from "react";
import {
  Activity, ArrowRight, Bot, ChevronRight, CloudUpload, FileCheck2,
  FileText, Files, Gauge, HardDrive, LayoutDashboard, LoaderCircle, LockKeyhole,
  Menu, MessageSquareText, Plus, RefreshCw, Search, Send, Sparkles, Trash2,
  Upload, X, Zap,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { api } from "./services/api";
import type { ChatMessage, Conversation, DocumentRecord, HealthResponse, ModelRecord, SystemMetrics } from "./types/api";

type View = "Overview" | "Documents" | "AI assistant" | "System health";
const navigation: { name: View; icon: typeof LayoutDashboard }[] = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "Documents", icon: Files },
  { name: "AI assistant", icon: MessageSquareText },
];

const shortDate = (value?: string) => value ? new Date(value).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }) : "—";
const readableSize = (value?: number) => value == null ? "—" : value < 1024 ? `${value} B` : value < 1024 * 1024 ? `${(value / 1024).toFixed(0)} KB` : `${(value / 1024 / 1024).toFixed(1)} MB`;
const humanize = (value: string) => value.replace(/[_-]/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

function App() {
  const [view, setView] = useState<View>("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [docsLoading, setDocsLoading] = useState(true);
  const [docsError, setDocsError] = useState("");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);
  const [models, setModels] = useState<ModelRecord[]>([]);
  const [systemError, setSystemError] = useState("");
  const [selectedDoc, setSelectedDoc] = useState<DocumentRecord | null>(null);
  const [viewerPage, setViewerPage] = useState<number | undefined>();
  const [modal, setModal] = useState<"viewer" | "summary" | "compare" | null>(null);
  const [summary, setSummary] = useState("");
  const [comparison, setComparison] = useState("");
  const [resultCitations, setResultCitations] = useState<NonNullable<ChatMessage["citations"]>>([]);
  const [working, setWorking] = useState(false);
  const [actionError, setActionError] = useState("");
  const [uploading, setUploading] = useState<{ name: string; progress: number } | null>(null);
  const [query, setQuery] = useState("");
  const [querying, setQuerying] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<string>();
  const [chatError, setChatError] = useState("");
  const [search, setSearch] = useState("");
  const [selectedForCompare, setSelectedForCompare] = useState<string[]>([]);
  const [indexMessage, setIndexMessage] = useState("");
  const fileInput = useRef<HTMLInputElement>(null);
  const searchInput = useRef<HTMLInputElement>(null);

  const loadDocuments = useCallback(async (showLoading = true) => {
    if (showLoading) setDocsLoading(true);
    setDocsError("");
    try {
      const nextDocuments = await api.documents();
      setDocuments(nextDocuments);
      const documentIds = new Set(nextDocuments.filter((document) => document.status === "ready").map((document) => document.id));
      setSelectedForCompare((selected) => selected.filter((id) => documentIds.has(id)));
    }
    catch (error) { setDocsError(error instanceof Error ? error.message : "Could not load documents."); }
    finally { if (showLoading) setDocsLoading(false); }
  }, []);

  const loadSystem = useCallback(async () => {
    setSystemError("");
    const [healthResult, metricsResult, modelsResult] = await Promise.allSettled([api.health(), api.metrics(), api.models()]);
    const errors: string[] = [];
    if (healthResult.status === "fulfilled") setHealth(healthResult.value);
    else { setHealth(null); errors.push(`Health: ${healthResult.reason instanceof Error ? healthResult.reason.message : "unavailable"}`); }
    if (metricsResult.status === "fulfilled") setMetrics(metricsResult.value);
    else { setMetrics(null); errors.push(`Metrics: ${metricsResult.reason instanceof Error ? metricsResult.reason.message : "unavailable"}`); }
    if (modelsResult.status === "fulfilled") setModels(modelsResult.value);
    else { setModels([]); errors.push(`Models: ${modelsResult.reason instanceof Error ? modelsResult.reason.message : "unavailable"}`); }
    setSystemError(errors.join(" · "));
  }, []);

  useEffect(() => { void loadDocuments(); void loadSystem(); }, [loadDocuments, loadSystem]);
  useEffect(() => {
    const timer = window.setInterval(() => { void loadSystem(); }, 10000);
    return () => window.clearInterval(timer);
  }, [loadSystem]);
  const hasActiveProcessing = documents.some((document) => document.status === "queued" || document.status === "processing");
  useEffect(() => {
    if (!hasActiveProcessing) return;
    const timer = window.setInterval(() => { void loadDocuments(false); }, 1500);
    return () => window.clearInterval(timer);
  }, [hasActiveProcessing, loadDocuments]);
  useEffect(() => {
    if (view === "AI assistant") {
      api.conversations().then(setConversations).catch((error: Error) => setChatError(error.message));
    }
  }, [view]);
  useEffect(() => {
    const focusSearch = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k" && view === "Documents") {
        event.preventDefault();
        searchInput.current?.focus();
      }
    };
    window.addEventListener("keydown", focusSearch);
    return () => window.removeEventListener("keydown", focusSearch);
  }, [view]);

  const openDocument = async (document: DocumentRecord, page?: number) => {
    setSelectedDoc(document);
    setViewerPage(page);
    setModal("viewer");
    setActionError("");
    try { setSelectedDoc(await api.document(document.id)); }
    catch (error) { setActionError(error instanceof Error ? error.message : "Could not load this document."); }
  };

  const uploadFile = async (file?: File) => {
    if (!file) return;
    setUploading({ name: file.name, progress: 0 });
    setActionError("");
    try {
      await api.uploadDocument(file, (progress) => setUploading({ name: file.name, progress }));
      setUploading(null);
      await loadDocuments();
    } catch (error) {
      setUploading(null);
      setActionError(error instanceof Error ? error.message : "Upload failed.");
    }
  };

  const uploadFiles = async (files: File[]) => {
    for (const file of files) await uploadFile(file);
  };

  const deleteDocument = async (document: DocumentRecord) => {
    if (!window.confirm(`Delete “${document.filename}”? This action cannot be undone.`)) return;
    setActionError("");
    try { await api.deleteDocument(document.id); await loadDocuments(); }
    catch (error) { setActionError(error instanceof Error ? error.message : "Could not delete the document."); }
  };

  const processDocument = async (document: DocumentRecord) => {
    setWorking(true); setActionError("");
    try { await api.processDocument(document.id); await loadDocuments(); }
    catch (error) { setActionError(error instanceof Error ? error.message : "Could not process the document."); }
    finally { setWorking(false); }
  };

  const submitChat = async (event: FormEvent) => {
    event.preventDefault();
    const question = query.trim();
    if (!question || querying) return;
    setQuery(""); setQuerying(true); setChatError("");
    const userMessage: ChatMessage = { id: `local-${Date.now()}`, role: "user", content: question };
    setMessages((items) => [...items, userMessage]);
    try {
      const response = await api.chat(question, conversationId);
      setConversationId(response.conversation_id);
      setMessages((items) => [...items, {
        id: `answer-${Date.now()}`, role: "assistant", content: response.answer, citations: response.citations ?? [],
      }]);
      api.conversations().then(setConversations).catch(() => undefined);
    } catch (error) {
      setMessages((items) => items.filter((item) => item.id !== userMessage.id));
      setQuery(question);
      setChatError(error instanceof Error ? error.message : "Could not get an answer.");
    } finally { setQuerying(false); }
  };

  const loadConversation = async (id: string) => {
    setConversationId(id); setChatError("");
    try { setMessages(await api.conversation(id)); }
    catch (error) { setChatError(error instanceof Error ? error.message : "Could not load this conversation."); }
  };

  const createConversation = async () => {
    setChatError("");
    try {
      const created = await api.createConversation();
      setConversationId(created.id);
      setMessages([]);
      setConversations((items) => [created, ...items.filter((item) => item.id !== created.id)]);
    } catch (error) {
      setChatError(error instanceof Error ? error.message : "Could not create a conversation.");
    }
  };

  const deleteConversation = async (conversation: Conversation) => {
    if (!window.confirm(`Delete conversation “${conversation.title}”? This action cannot be undone.`)) return;
    setChatError("");
    try {
      await api.deleteConversation(conversation.id);
      setConversations((items) => items.filter((item) => item.id !== conversation.id));
      if (conversationId === conversation.id) {
        setConversationId(undefined);
        setMessages([]);
      }
    } catch (error) {
      setChatError(error instanceof Error ? error.message : "Could not delete the conversation.");
    }
  };

  const openCitation = async (citation: NonNullable<ChatMessage["citations"]>[number]) => {
    const document = documents.find((item) => item.id === citation.document_id);
    if (document) {
      await openDocument(document, citation.page);
      return;
    }
    setActionError("");
    try {
      await openDocument(await api.document(citation.document_id), citation.page);
    } catch (error) {
      setChatError(error instanceof Error ? error.message : "Could not open the cited document.");
    }
  };

  const filteredDocs = useMemo(() => documents.filter((item) => item.filename.toLowerCase().includes(search.toLowerCase())), [documents, search]);
  const readyCount = documents.filter((item) => item.status.toLowerCase() === "ready").length;

  return (
    <div className="app-shell">
      {sidebarOpen && <button className="mobile-scrim" aria-label="Close menu" onClick={() => setSidebarOpen(false)} />}
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand"><div className="brand-mark"><Sparkles size={18} /></div><span>documind</span><span className="brand-pill">AI</span>
          <button className="icon-button sidebar-close" aria-label="Close navigation" onClick={() => setSidebarOpen(false)}><X size={18} /></button>
        </div>
        <div className="workspace-switch"><span className="workspace-avatar">D</span><span className="workspace-text"><b>DocuMind library</b><small>{health ? `API ${humanize(health.status)}` : "API unavailable"}</small></span></div>
        <nav className="nav-list" aria-label="Main navigation">
          <p className="nav-label">WORKSPACE</p>
          {navigation.map(({ name, icon: Icon }) => (
            <button key={name} className={`nav-item ${view === name ? "active" : ""}`} onClick={() => { setView(name); setSidebarOpen(false); }}>
              <Icon size={17} strokeWidth={1.8} /><span>{name}</span>{name === "Documents" && documents.length > 0 && <span className="nav-count">{documents.length}</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="storage-card"><div className="storage-title"><span><HardDrive size={14} /> Library</span><span>{documents.length} docs</span></div>
            <p>{documents.filter((document) => document.status.toLowerCase() === "ready").length} ready · {documents.length} total</p>
          </div>
          <div className="profile-row"><div className="profile-avatar">D</div><div className="profile-info"><b>DocuMind client</b><small>Browser session</small></div></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <button className="icon-button menu-button" aria-label="Open navigation" onClick={() => setSidebarOpen(true)}><Menu size={20} /></button>
          <div className="breadcrumbs"><span>Workspace</span><ChevronRight size={14} /><b>{view}</b></div>
        </header>
        <div className="content">
          {view === "Overview" && <Dashboard documents={documents} models={models} readyCount={readyCount} docsLoading={docsLoading} docsError={docsError}
            health={health} metrics={metrics} systemError={systemError} fileInput={fileInput} uploading={uploading} actionError={actionError}
            onUpload={(files) => void uploadFiles(files)} onNavigate={setView} onRefresh={() => { void loadDocuments(); void loadSystem(); }} onOpen={(d) => void openDocument(d)} />}
          {view === "Documents" && <DocumentsPage documents={filteredDocs} allDocuments={documents} loading={docsLoading} error={docsError}
            search={search} setSearch={setSearch} searchInput={searchInput} fileInput={fileInput} uploading={uploading} actionError={actionError}
            selectedForCompare={selectedForCompare} onToggleCompare={(id) => setSelectedForCompare((ids) => ids.includes(id) ? ids.filter((x) => x !== id) : [...ids, id])}
            onUpload={(files) => void uploadFiles(files)} onRefresh={() => void loadDocuments()} onOpen={(d) => void openDocument(d)}
            onDelete={(d) => void deleteDocument(d)} onProcess={(d) => void processDocument(d)} onSummarize={async (d) => {
              setWorking(true); setActionError(""); setSummary(""); setResultCitations([]); setModal("summary");
              try {
                const result = await api.summarize(d.id);
                setSummary(result.summary ?? "");
                setResultCitations(result.citations ?? []);
              }
              catch (error) { setActionError(error instanceof Error ? error.message : "Could not summarize document."); }
              finally { setWorking(false); }
            }} onCompare={async () => {
              if (selectedForCompare.length < 2) return;
              setWorking(true); setActionError(""); setComparison(""); setResultCitations([]); setModal("compare");
              try {
                const result = await api.compare(selectedForCompare);
                setComparison(result.comparison ?? "");
                setResultCitations(result.citations ?? []);
              }
              catch (error) { setActionError(error instanceof Error ? error.message : "Could not compare documents."); }
              finally { setWorking(false); }
            }} working={working} />}
          {view === "AI assistant" && <AssistantPage messages={messages} conversations={conversations} query={query} setQuery={setQuery} querying={querying}
            conversationId={conversationId} error={chatError} onSubmit={(event) => void submitChat(event)} onNew={() => void createConversation()}
            onLoadConversation={(id) => void loadConversation(id)} onDeleteConversation={(item) => void deleteConversation(item)} onCitation={(citation) => void openCitation(citation)} />}
          {view === "System health" && <SystemPage health={health} metrics={metrics} models={models} error={systemError} onRefresh={() => void loadSystem()}
            onRebuild={async () => {
              setIndexMessage("");
              try {
                const result = await api.rebuildIndex();
                setIndexMessage(result.message ?? `Index rebuilt: ${result.chunks} chunks using ${result.backend}.`);
              } catch (e) {
                setIndexMessage(e instanceof Error ? `Error: ${e.message}` : "Index rebuild failed.");
              }
            }} indexMessage={indexMessage} />}
        </div>
      </main>
      {modal && <Modal title={modal === "viewer" ? selectedDoc?.filename ?? "Document" : modal === "summary" ? "Document summary" : "Document comparison"} onClose={() => { setModal(null); setActionError(""); }}>
        {modal === "viewer" && selectedDoc && <div className="viewer-content">
          <div className="viewer-meta"><FileText size={17} /><span>{selectedDoc.filename}</span><StatusBadge status={selectedDoc.status} /><span className="viewer-meta-end">{readableSize(selectedDoc.size_bytes)}</span></div>
          {viewerPage && <div className="page-context"><FileCheck2 size={15} /> Citation points to page {viewerPage}</div>}
          {actionError ? <ErrorNotice message={actionError} /> : <pre className="document-text">{viewerPage
            ? selectedDoc.pages?.find((page) => page.page === viewerPage)?.text || "No extracted text is available for this cited page."
            : selectedDoc.extracted_text ?? selectedDoc.content ?? "No extracted text is available for this document."}</pre>}
          <div className="modal-actions"><button className="button button-secondary" onClick={() => { setModal(null); setView("Documents"); }}>Close</button></div>
        </div>}
        {(modal === "summary" || modal === "compare") && <div className="result-content">
          {working ? <Loading label={modal === "summary" ? "Generating summary…" : "Comparing documents…"} /> : actionError ? <ErrorNotice message={actionError} /> :
            <><p className="result-text">{modal === "summary" ? summary : comparison}</p>
              {!!resultCitations.length && <div className="citations"><span className="citation-label">SOURCES</span>{resultCitations.map((citation, index) =>
                <button key={`${citation.document_id}-${index}`} className="citation-chip" onClick={() => void openCitation(citation)}>
                  <FileText size={14} /><span>{citation.document_name}{citation.page ? ` · p. ${citation.page}` : ""}</span><ArrowRight size={13} />
                </button>)}</div>}
            </>}
          <div className="modal-actions"><button className="button button-secondary" onClick={() => setModal(null)}>Done</button></div>
        </div>}
      </Modal>}
    </div>
  );
}
export default App;

function PageHeading({ eyebrow, title, description, children }: { eyebrow?: string; title: string; description: string; children?: ReactNode }) {
  return <div className="page-heading"><div>{eyebrow && <div className="eyebrow">{eyebrow}</div>}<h1>{title}</h1><p>{description}</p></div>{children && <div className="heading-actions">{children}</div>}</div>;
}
function Button({ children, variant = "primary", onClick, disabled, type = "button" }: { children: ReactNode; variant?: "primary" | "secondary" | "quiet"; onClick?: () => void; disabled?: boolean; type?: "button" | "submit" }) {
  return <button type={type} className={`button button-${variant}`} onClick={onClick} disabled={disabled}>{children}</button>;
}
function Loading({ label = "Loading…" }: { label?: string }) { return <div className="loading-state"><LoaderCircle className="spin" size={18} />{label}</div>; }
function ErrorNotice({ message }: { message: string }) { return <div className="error-notice"><Zap size={16} /><span>{message}</span></div>; }
function EmptyState({ icon: Icon, title, detail, action }: { icon: typeof FileText; title: string; detail: string; action?: ReactNode }) {
  return <div className="empty-state"><div className="empty-icon"><Icon size={21} /></div><h3>{title}</h3><p>{detail}</p>{action}</div>;
}
function StatusBadge({ status }: { status: string }) {
  const normalized = status.toLowerCase();
  return <span className={`status-badge ${normalized === "ready" || normalized === "healthy" ? "status-ready" : normalized === "failed" || normalized === "error" ? "status-failed" : normalized === "queued" || normalized === "processing" ? "status-processing" : "status-neutral"}`}>
    <span />{humanize(status)}
  </span>;
}
function MetricCard({ label, value, detail, icon: Icon }: { label: string; value: string; detail: string; icon: typeof Files }) {
  return <div className="metric-card"><div className="metric-label">{label}<span className="metric-icon"><Icon size={17} /></span></div><div className="metric-value">{value}</div><div className="metric-detail">{detail}</div></div>;
}
function DocumentIcon({ filename }: { filename: string }) {
  const extension = filename.split(".").pop()?.toLowerCase();
  return <span className={`file-icon ${extension === "pdf" ? "file-icon-pdf" : extension === "docx" ? "file-icon-docx" : ""}`}><FileText size={17} /></span>;
}
function UploadDropZone({ fileInput, onUpload }: { fileInput: React.RefObject<HTMLInputElement>; onUpload: (files: File[]) => void }) {
  const [dragging, setDragging] = useState(false);
  return <div className={`drop-zone ${dragging ? "drag-over" : ""}`} onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
    onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); onUpload(Array.from(event.dataTransfer.files)); }}>
    <div className="drop-icon"><CloudUpload size={22} /></div>
    <div><b>Drop files to upload</b><p>PDF, DOCX, and TXT files</p></div>
    <Button variant="secondary" onClick={() => fileInput.current?.click()}>Browse files</Button>
  </div>;
}
function UploadProgress({ uploading }: { uploading: { name: string; progress: number } }) {
  return <div className="upload-progress"><div className="upload-file"><LoaderCircle className="spin" size={17} /><span><b>Uploading {uploading.name}</b><small>{uploading.progress}% complete</small></span></div><div className="progress-track"><i style={{ width: `${uploading.progress}%` }} /></div></div>;
}
function Dashboard({ documents, models, readyCount, docsLoading, docsError, health, metrics, systemError, fileInput, uploading, actionError, onUpload, onNavigate, onRefresh, onOpen }:
  { documents: DocumentRecord[]; models: ModelRecord[]; readyCount: number; docsLoading: boolean; docsError: string; health: HealthResponse | null; metrics: SystemMetrics | null; systemError: string; fileInput: React.RefObject<HTMLInputElement>; uploading: { name: string; progress: number } | null; actionError: string; onUpload: (files: File[]) => void; onNavigate: (view: View) => void; onRefresh: () => void; onOpen: (doc: DocumentRecord) => void }) {
  const recent = [...documents].sort((a, b) => (b.created_at ?? "").localeCompare(a.created_at ?? "")).slice(0, 5);
  return <>
    <PageHeading eyebrow="DOCUMENT INTELLIGENCE" title="Your Documents, Intelligently Connected." description="Bring your files together and turn them into a knowledge base you can explore with AI.">
      <Button variant="secondary" onClick={onRefresh}><RefreshCw size={15} />Refresh</Button><Button onClick={() => onNavigate("Documents")}><Plus size={16} />Add documents</Button>
    </PageHeading>
    <input ref={fileInput} type="file" accept=".pdf,.docx,.txt" multiple hidden onChange={(event) => { onUpload(Array.from(event.target.files ?? [])); event.target.value = ""; }} />
    {(docsError || systemError) && <ErrorNotice message={[docsError, systemError].filter(Boolean).join(" · ")} />}
    {actionError && <ErrorNotice message={actionError} />}
    <UploadDropZone fileInput={fileInput} onUpload={onUpload} />
    {uploading && <UploadProgress uploading={uploading} />}
    <div className="metrics-grid">
      <MetricCard label="Total documents" value={docsLoading ? "—" : String(documents.length)} detail={`${readyCount} ready for AI`} icon={Files} />
      <MetricCard label="Ready documents" value={docsLoading ? "—" : String(readyCount)} detail="Processed and ready in the API" icon={FileCheck2} />
      <MetricCard label="System status" value={health ? humanize(health.status) : "Unavailable"} detail={health?.version ? `API v${health.version}` : "Live API health check"} icon={Activity} />
      <MetricCard label="Active jobs" value={metrics?.active_jobs == null ? "—" : String(metrics.active_jobs)} detail="Reported by the API" icon={Zap} />
    </div>
    <div className="dashboard-grid">
      <section className="panel recent-panel"><div className="panel-heading"><div><h2>Recent documents</h2><p>Your latest additions to the library</p></div><button className="text-link" onClick={() => onNavigate("Documents")}>View all <ArrowRight size={14} /></button></div>
        {docsLoading ? <Loading label="Loading your library…" /> : docsError ? <div className="inline-error">{docsError}</div> : recent.length ? <div className="table-scroll"><table><thead><tr><th>DOCUMENT</th><th>STATUS</th><th>ADDED</th><th /></tr></thead><tbody>{recent.map((doc) => <tr key={doc.id} onClick={() => onOpen(doc)} className="clickable-row"><td><div className="file-cell"><DocumentIcon filename={doc.filename} /><span><b>{doc.filename}</b><small>{doc.page_count != null ? `${doc.page_count} pages · ` : ""}{readableSize(doc.size_bytes)}</small></span></div></td><td><StatusBadge status={doc.status} /></td><td className="muted-cell">{shortDate(doc.created_at)}</td><td><ChevronRight size={16} className="row-chevron" /></td></tr>)}</tbody></table></div> :
          <EmptyState icon={Files} title="Your library is ready" detail="Upload a document to start asking questions and generating summaries." action={<Button onClick={() => onNavigate("Documents")}><Upload size={15} />Upload a document</Button>} />}
      </section>
      <section className="panel assistant-card"><div className="assistant-art"><div className="assistant-orbit"><div><Sparkles size={25} /></div></div></div><div className="assistant-copy"><span className="feature-label"><Sparkles size={13} /> YOUR AI WORKSPACE</span><h2>Answers grounded in<br />your documents.</h2><p>Ask a question, explore your library, and get answers with clear citations.</p><Button onClick={() => onNavigate("AI assistant")}>Open AI assistant <ArrowRight size={15} /></Button></div></section>
    </div>
    <div className="lower-grid">
      <section className="panel quick-panel"><div className="panel-heading"><div><h2>Quick actions</h2><p>Pick up where you left off</p></div></div><div className="quick-actions">
        <button onClick={() => onNavigate("AI assistant")}><span className="quick-icon violet"><MessageSquareText size={18} /></span><span><b>Ask your documents</b><small>Get cited answers from your library</small></span><ArrowRight size={15} /></button>
        <button onClick={() => onNavigate("Documents")}><span className="quick-icon blue"><CloudUpload size={18} /></span><span><b>Upload documents</b><small>Add files to your knowledge base</small></span><ArrowRight size={15} /></button>
        <button onClick={() => onNavigate("System health")}><span className="quick-icon mint"><Gauge size={18} /></span><span><b>Check system health</b><small>View live service status and models</small></span><ArrowRight size={15} /></button>
      </div></section>
      <section className="panel status-panel"><div className="panel-heading"><div><h2>System overview</h2><p>Live status from your API</p></div><button className="icon-button" aria-label="Open system health" onClick={() => onNavigate("System health")}><ArrowRight size={16} /></button></div>
        <div className="system-line"><span className="system-line-icon"><Activity size={16} /></span><span><b>API service</b><small>{health ? "Health endpoint responded" : "Waiting for API response"}</small></span><StatusBadge status={health?.status ?? "unavailable"} /></div>
        <div className="system-line"><span className="system-line-icon"><Bot size={16} /></span><span><b>AI models</b><small>{models.length ? `${models.length} model${models.length === 1 ? "" : "s"} reported` : "No model data available"}</small></span><span className="system-number">{models.length || "—"}</span></div>
        <div className="system-line"><span className="system-line-icon"><Zap size={16} /></span><span><b>Active jobs</b><small>Currently processing</small></span><span className="system-number">{metrics?.active_jobs ?? "—"}</span></div>
      </section>
    </div>
  </>;
}

function DocumentsPage(props: {
  documents: DocumentRecord[]; allDocuments: DocumentRecord[]; loading: boolean; error: string; search: string; setSearch: (s: string) => void;
  searchInput: React.RefObject<HTMLInputElement>; fileInput: React.RefObject<HTMLInputElement>; uploading: { name: string; progress: number } | null; actionError: string; selectedForCompare: string[];
  onToggleCompare: (id: string) => void; onUpload: (files: File[]) => void; onRefresh: () => void; onOpen: (doc: DocumentRecord) => void; onDelete: (doc: DocumentRecord) => void;
  onProcess: (doc: DocumentRecord) => void; onSummarize: (doc: DocumentRecord) => void; onCompare: () => void; working: boolean;
}) {
  const { documents, allDocuments, loading, error, search, setSearch, searchInput, fileInput, uploading, actionError, selectedForCompare } = props;
  return <>
    <PageHeading eyebrow="KNOWLEDGE BASE" title="Documents" description="Upload, organize, and explore your team's source documents.">
      <Button variant="secondary" onClick={props.onRefresh}><RefreshCw size={15} />Refresh</Button><Button onClick={() => fileInput.current?.click()}><Upload size={15} />Upload documents</Button>
    </PageHeading>
    <input ref={fileInput} type="file" accept=".pdf,.docx,.txt" multiple hidden onChange={(event) => { props.onUpload(Array.from(event.target.files ?? [])); event.target.value = ""; }} />
    {uploading && <UploadProgress uploading={uploading} />}
    {error && <ErrorNotice message={error} />}{actionError && <ErrorNotice message={actionError} />}
    <UploadDropZone fileInput={fileInput} onUpload={props.onUpload} />
    <div className="library-toolbar"><div><h2>All documents <span className="subtle-count">{allDocuments.length}</span></h2><p>Manage your indexed content</p></div>
      <div className="toolbar-actions">{selectedForCompare.length > 0 && <Button variant="secondary" disabled={selectedForCompare.length < 2 || props.working} onClick={props.onCompare}>Compare ({selectedForCompare.length})</Button>}
        <label className="search-field"><Search size={16} /><input ref={searchInput} placeholder="Search documents…" value={search} onChange={(e) => setSearch(e.target.value)} /><kbd>Ctrl/⌘ K</kbd></label></div>
    </div>
    <section className="panel document-table-panel">
      {loading ? <Loading label="Loading documents…" /> : documents.length ? <div className="table-scroll"><table className="document-table"><thead><tr><th><span className="sr-only">Compare</span></th><th>NAME</th><th>STATUS</th><th>SIZE</th><th>ADDED</th><th>ACTIONS</th></tr></thead>
        <tbody>{documents.map((doc) => <tr key={doc.id}><td><input aria-label={`Select ${doc.filename} for comparison`} className="compare-check" type="checkbox" checked={selectedForCompare.includes(doc.id)} disabled={doc.status.toLowerCase() !== "ready"} onChange={() => props.onToggleCompare(doc.id)} /></td>
          <td><button className="file-cell file-button" onClick={() => props.onOpen(doc)}><DocumentIcon filename={doc.filename} /><span><b>{doc.filename}</b><small>{doc.page_count != null ? `${doc.page_count} pages` : doc.content_type || "Document"}</small></span></button></td>
          <td title={doc.error || undefined}><StatusBadge status={doc.status} /></td><td className="muted-cell">{readableSize(doc.size_bytes)}</td><td className="muted-cell">{shortDate(doc.created_at)}</td>
          <td><div className="row-actions"><button title="Open viewer" aria-label={`View ${doc.filename}`} onClick={() => props.onOpen(doc)}><FileText size={16} /></button>
            {doc.status.toLowerCase() !== "ready" && <button title="Process document" aria-label={`Process ${doc.filename}`} onClick={() => props.onProcess(doc)} disabled={props.working || ["queued", "processing"].includes(doc.status.toLowerCase())}><RefreshCw size={15} /></button>}
            <button title="Summarize" aria-label={`Summarize ${doc.filename}`} onClick={() => props.onSummarize(doc)} disabled={props.working || doc.status.toLowerCase() !== "ready"}><Sparkles size={16} /></button>
            <button title="Delete" aria-label={`Delete ${doc.filename}`} onClick={() => props.onDelete(doc)}><Trash2 size={16} /></button></div></td></tr>)}</tbody></table></div> :
        <EmptyState icon={Files} title={search ? "No matching documents" : "No documents yet"} detail={search ? "Try a different search term." : "Upload a file to start building your searchable knowledge base."} action={!search && <Button onClick={() => fileInput.current?.click()}><Upload size={15} />Upload your first document</Button>} />}
    </section>
  </>;
}

function AssistantPage({ messages, conversations, query, setQuery, querying, conversationId, error, onSubmit, onNew, onLoadConversation, onDeleteConversation, onCitation }:
  { messages: ChatMessage[]; conversations: Conversation[]; query: string; setQuery: (s: string) => void; querying: boolean; conversationId?: string; error: string; onSubmit: (e: FormEvent) => void; onNew: () => void; onLoadConversation: (id: string) => void; onDeleteConversation: (conversation: Conversation) => void; onCitation: (citation: NonNullable<ChatMessage["citations"]>[number]) => void }) {
  const messagesEnd = useRef<HTMLDivElement>(null);
  useEffect(() => { messagesEnd.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [messages, querying]);
  return <>
    <PageHeading eyebrow="YOUR DOCUMENTS, IN DIALOGUE" title="AI assistant" description="Ask questions across your library. Answers are grounded in your sources." />
    <div className="assistant-layout">
      <aside className="conversation-sidebar panel"><Button onClick={onNew}><Plus size={15} />New conversation</Button><div className="conversation-heading">RECENT CONVERSATIONS</div>
        {conversations.length ? conversations.map((item) => <div key={item.id} className={`conversation-entry ${item.id === conversationId ? "selected" : ""}`}>
          <button className="conversation-item" onClick={() => onLoadConversation(item.id)}><MessageSquareText size={15} /><span>{item.title}</span></button>
          <button className="conversation-delete" aria-label={`Delete conversation ${item.title}`} title="Delete conversation" onClick={() => onDeleteConversation(item)}><Trash2 size={14} /></button>
        </div>) :
          <p className="conversation-empty">Your conversation history will appear here.</p>}
      </aside>
      <section className="chat-panel panel">
        <div className="chat-top"><span className="chat-avatar"><Sparkles size={17} /></span><span><b>DocuMind assistant</b><small>Grounded in your library</small></span><span className="chat-secure"><LockKeyhole size={13} />Private</span></div>
        <div className="chat-messages">
          {!messages.length && !querying && <div className="chat-welcome"><div className="welcome-spark"><Sparkles size={21} /></div><h2>What would you like to know?</h2><p>Ask a question about the documents in your library. Answers include source citations you can open.</p></div>}
          {messages.map((message) => <div key={message.id} className={`message-row ${message.role}`}><div className="message-avatar">{message.role === "assistant" ? <Sparkles size={15} /> : "AM"}</div><div className="message-body"><span className="message-author">{message.role === "assistant" ? "DocuMind" : "You"}</span>
            <div className="markdown-content"><ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown></div>
            {!!message.citations?.length && <div className="citations"><span className="citation-label">SOURCES</span>{message.citations.map((citation, index) => <button key={`${citation.document_id}-${index}`} className="citation-chip" onClick={() => onCitation(citation)}><FileText size={14} /><span>{citation.document_name}{citation.page ? ` · p. ${citation.page}` : ""}</span><ArrowRight size={13} /></button>)}</div>}</div></div>)}
          {querying && <div className="message-row assistant"><div className="message-avatar"><Sparkles size={15} /></div><div className="message-body"><span className="message-author">DocuMind</span><div className="typing-indicator"><i /><i /><i /> Searching your documents…</div></div></div>}
          {error && <ErrorNotice message={error} />}
          <div ref={messagesEnd} />
        </div>
        <form className="chat-composer" onSubmit={onSubmit}><textarea value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Ask a question about your documents…" rows={2} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); e.currentTarget.form?.requestSubmit(); } }} />
          <div className="composer-footer"><span><LockKeyhole size={13} /> Responses are generated from your documents</span><button aria-label="Send message" type="submit" className="send-button" disabled={!query.trim() || querying}><Send size={16} /></button></div>
        </form>
      </section>
    </div>
  </>;
}

function SystemPage({ health, metrics, models, error, onRefresh, onRebuild, indexMessage }:
  { health: HealthResponse | null; metrics: SystemMetrics | null; models: ModelRecord[]; error: string; onRefresh: () => void; onRebuild: () => void; indexMessage: string }) {
  return <>
    <PageHeading eyebrow="OPERATIONS" title="System health" description="Live service status and infrastructure metrics reported by your API.">
      <Button variant="secondary" onClick={onRefresh}><RefreshCw size={15} />Refresh status</Button>
    </PageHeading>
    {error && <ErrorNotice message={error} />}
    <div className="system-health-grid">
      <section className="panel health-summary"><div className="panel-heading"><div><h2>Service status</h2><p>GET /api/health</p></div><Activity size={18} className="section-icon" /></div>
        {health ? <div className="health-state"><div className="health-pulse"><span /></div><div><h3>{humanize(health.status)}</h3><p>{health.version ? `Service version ${health.version}` : "Health check returned successfully"}</p></div><StatusBadge status={health.status} /></div> :
          <EmptyState icon={Activity} title="Health status unavailable" detail="The API has not returned a successful health check." />}
      </section>
      <section className="panel metrics-panel"><div className="panel-heading"><div><h2>Resource metrics</h2><p>GET /api/system/metrics</p></div><Gauge size={18} className="section-icon" /></div>
        {metrics ? <div className="resource-list">{Object.entries(metrics).map(([key, value]) => <div className="resource-row" key={key}><span>{humanize(key)}</span><b>{typeof value === "number" && key.endsWith("_percent") ? `${value}%` : typeof value === "number" && key === "uptime_seconds" ? `${Math.floor(value / 3600)}h ${Math.floor((value % 3600) / 60)}m` : String(value)}</b>
          {typeof value === "number" && key.endsWith("_percent") && <div className="resource-bar"><i style={{ width: `${Math.min(Math.max(value, 0), 100)}%` }} /></div>}</div>)}</div> :
          <EmptyState icon={Gauge} title="No metrics available" detail="Resource values will appear when the API reports them." />}
      </section>
    </div>
    <section className="panel models-panel"><div className="panel-heading"><div><h2>AI models</h2><p>Models currently exposed by your API</p></div><Bot size={18} className="section-icon" /></div>
      {models.length ? <div className="model-grid">{models.map((model, i) => <div className="model-card" key={`${model.name}-${i}`}><span className="model-icon"><Bot size={18} /></span><span><b>{model.name}</b><small>{model.provider ?? "Configured model"}</small></span><StatusBadge status={model.status ?? "available"} /></div>)}</div> :
        <EmptyState icon={Bot} title="No model data returned" detail="Model availability will be shown here when reported by the API." />}
    </section>
    <section className="panel index-panel"><div><h2>Document index</h2><p>Request a rebuild of the search index from your current document library.</p>{indexMessage && <div className={indexMessage.startsWith("Error:") ? "inline-error" : "inline-success"}>{indexMessage}</div>}</div><Button variant="secondary" onClick={onRebuild}><RefreshCw size={15} />Rebuild index</Button></section>
  </>;
}

function Modal({ title, children, onClose }: { title: string; children: ReactNode; onClose: () => void }) {
  return <div className="modal-backdrop" role="presentation" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}><section className="modal" role="dialog" aria-modal="true" aria-label={title}>
    <header className="modal-header"><h2>{title}</h2><button className="icon-button" aria-label="Close dialog" onClick={onClose}><X size={18} /></button></header>{children}
  </section></div>;
}
