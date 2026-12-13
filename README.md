# ✨ DocuMind — AI-Powered Document Intelligence Assistant

\<p align="center">
&#x20; \<img src="docs/screenshots/06-dashboard.png" alt="DocuMind Dashboard" width="100%">
\</p>

\<p align="center">
&#x20; \<strong>Transform your documents into an intelligent, searchable knowledge base.\</strong>
\</p>

\<p align="center">
&#x20; \<img src="[https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge\&logo=python\&logoColor=white)">
&#x20; \<img src="[https://img.shields.io/badge/React-TypeScript-3178C6?style=for-the-badge&logo=react&logoColor=white](https://img.shields.io/badge/React-TypeScript-3178C6?style=for-the-badge\&logo=react\&logoColor=white)">
&#x20; \<img src="[https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge\&logo=fastapi\&logoColor=white)">
&#x20; \<img src="[https://img.shields.io/badge/Ollama-Local_AI-black?style=for-the-badge](https://img.shields.io/badge/Ollama-Local_AI-black?style=for-the-badge)">
\</p>

\<p align="center">
&#x20; \<img src="[https://img.shields.io/badge/RAG-Hybrid_Retrieval-8B5CF6?style=for-the-badge](https://img.shields.io/badge/RAG-Hybrid_Retrieval-8B5CF6?style=for-the-badge)">
&#x20; \<img src="[https://img.shields.io/badge/FAISS-Vector_Search-00A6D6?style=for-the-badge](https://img.shields.io/badge/FAISS-Vector_Search-00A6D6?style=for-the-badge)">
&#x20; \<img src="[https://img.shields.io/badge/AI-Offline_Ready-22C55E?style=for-the-badge](https://img.shields.io/badge/AI-Offline_Ready-22C55E?style=for-the-badge)">
\</p>

---

## 🚀 Overview

**DocuMind** is an AI-powered document intelligence assistant that transforms static documents into an interactive knowledge base.

Users can upload PDF, DOCX and TXT documents, ask natural-language questions, retrieve relevant information and receive context-grounded answers with source citations.

Powered by Retrieval-Augmented Generation (RAG), DocuMind combines semantic search, BM25 keyword retrieval, cross-encoder reranking and locally hosted language models.

**Ask questions. Retrieve evidence. Get answers grounded in your documents.**

---

## 🖥️ Application Screenshots

Explore the DocuMind application through the screenshots below.

### 01. Overview Dashboard

\<p align="center">
&#x20; \<img src="docs/screenshots/06-dashboard.png" alt="DocuMind Dashboard" width="100%">
\</p>

\<p align="center">\<em>Centralized dashboard for document management, processing status and AI workspace access.\</em>\</p>

### 02. Document Management

\<p align="center">
&#x20; \<img src="docs/screenshots/04-document-management.png" alt="DocuMind Document Management" width="100%">
\</p>

\<p align="center">\<em>Upload, organize, search and manage documents in your knowledge base.\</em>\</p>

### 03. Document Upload Interface

\<p align="center">
&#x20; \<img src="docs/screenshots/05-upload-interface.png" alt="DocuMind Upload Interface" width="100%">
\</p>

\<p align="center">\<em>Select documents for uploading and processing.\</em>\</p>

### 04. AI Assistant Workspace

\<p align="center">
&#x20; \<img src="docs/screenshots/03-ai-assistant.png" alt="DocuMind AI Assistant" width="100%">
\</p>

\<p align="center">\<em>Interactive AI assistant for asking questions across uploaded documents.\</em>\</p>

### 05. Document-Based Question Answering

\<p align="center">
&#x20; \<img src="docs/screenshots/01-ai-chat-security.png" alt="DocuMind Security Question Answer" width="100%">
\</p>

\<p align="center">\<em>Context-grounded responses with document references and page citations.\</em>\</p>

### 06. Additional AI Conversation

\<p align="center">
&#x20; \<img src="docs/screenshots/02-ai-chat-cost.png" alt="DocuMind Cost Question Answer" width="100%">
\</p>

\<p align="center">\<em>Retrieve specific information and answers from uploaded documents.\</em>\</p>

---

## 🎯 Key Features

| Feature                   | Description                                       |
| ------------------------- | ------------------------------------------------- |
| 📄 Document Upload        | Upload PDF, DOCX and TXT files.                   |
| 🧠 AI-Powered Q&A         | Ask natural-language questions about documents.   |
| 🔍 Semantic Search        | Retrieve information using contextual meaning.    |
| ⚡ Hybrid Retrieval        | Combine semantic search with BM25.                |
| 🎯 Intelligent Reranking  | Improve relevance using a cross-encoder.          |
| 📚 Source Citations       | Display document names and page references.       |
| 💬 Conversation History   | Maintain previous conversations.                  |
| 🛡️ Hallucination Control | Abstain when supporting evidence is insufficient. |
| 🔒 Local AI Processing    | Generate answers using a locally hosted LLM.      |
| 📊 Document Management    | Track uploaded documents and processing status.   |
| 🌙 Dark Theme             | Modern, responsive user interface.                |
| 🔄 Persistent Indexing    | Store and reload document indexes.                |

---

## 🏗️ System Architecture

DocuMind follows a Retrieval-Augmented Generation architecture.

```mermaid
flowchart TD
    A["User"] --> B["React Frontend"]
    B --> C["FastAPI Backend"]
    C --> D["Document Processing"]
    D --> E["Text Extraction"]
    E --> F["Text Chunking"]
    F --> G["BGE Embeddings"]
    G --> H["FAISS Vector Database"]
    F --> I["BM25 Keyword Index"]

    J["User Question"] --> K["Query Processing"]
    K --> L["Hybrid Retrieval"]
    H --> L
    I --> L
    L --> M["Cross-Encoder Reranking"]
    M --> N["Relevant Context"]
    N --> O["Ollama - Llama 3.2 3B"]
    O --> P["Grounded Answer"]
    P --> Q["Source Citations"]
    Q --> B
```

### How It Works

1. Upload documents through the frontend.
2. Extract text using document-processing libraries.
3. Divide extracted content into searchable chunks.
4. Generate embeddings using BGE.
5. Store vector representations in FAISS.
6. Index document content using BM25.
7. Retrieve relevant chunks using hybrid search.
8. Rerank results using a cross-encoder.
9. Generate answers using the local Llama model.
10. Display answers with supporting source citations.

---

## 🧰 Technology Stack

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Lucide Icons

### Backend

- Python 3.11
- FastAPI
- Uvicorn
- SQLAlchemy
- SQLite

### Artificial Intelligence

- Ollama
- Llama 3.2 3B
- BAAI/bge-small-en-v1.5
- cross-encoder/ms-marco-MiniLM-L-6-v2

### Retrieval and Document Processing

- FAISS CPU
- BM25
- PyMuPDF
- python-docx
- Tesseract OCR

### Monitoring

- psutil
- Plotly

---

## 🧠 AI Models

| Model                                | Purpose                  |
| ------------------------------------ | ------------------------ |
| Llama 3.2 3B                         | Local answer generation  |
| BAAI/bge-small-en-v1.5               | Semantic embeddings      |
| cross-encoder/ms-marco-MiniLM-L-6-v2 | Search result reranking  |
| BM25                                 | Keyword retrieval        |
| FAISS                                | Vector similarity search |

---

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.11
- Node.js and npm
- Ollama
- Git

### 1. Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/DocuMind.git
cd DocuMind
```

### 2. Backend Setup

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure the environment variables and local model paths in `.env`.

### 3. Download the Local LLM

```bash
ollama pull llama3.2:3b
ollama serve
```

Ensure the embedding and reranking models are downloaded and configured locally.

### 4. Start Backend

From the project root:

```powershell
py -3.11 -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Backend: `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

### 5. Start Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`

---

## 📌 How to Use DocuMind

1. Open the DocuMind application.
2. Navigate to Documents.
3. Upload a PDF, DOCX or TXT file.
4. Wait until document processing and indexing finish.
5. Open the AI Assistant.
6. Ask questions about your uploaded documents.
7. Review generated answers and source citations.
8. Continue with follow-up questions.

---

## 🔐 Privacy and Offline Capability

DocuMind is designed for local AI processing.

- Ollama runs the language model locally.
- Embeddings and reranking can use locally stored models.
- FAISS supports local vector indexing.
- SQLite provides local metadata storage.
- The configured RAG workflow can run without external AI API calls.

**Note:** Internet access is required during initial installation and model downloads. Offline operation depends on downloading all required dependencies and models beforehand and configuring the application to use local resources.

---

## 🧪 Testing and Validation

The project includes validation of important components:

- PDF extraction and document processing.
- Text chunking.
- Semantic embedding generation.
- FAISS index creation and persistence.
- BM25 keyword retrieval.
- Hybrid search.
- Cross-encoder reranking.
- Local LLM inference.
- End-to-end RAG question answering.
- Source citation validation.
- Unsupported-question handling.

---

## 🚧 Future Enhancements

- Advanced OCR for scanned documents.
- Multi-document comparison.
- Document summarization.
- Multi-language document understanding.
- Advanced metadata filtering.
- Improved conversational memory.
- Additional document formats.
- Enterprise access controls.
- Advanced retrieval evaluation.

---

## 🤝 Contributing

Contributions, suggestions and bug reports are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Test your implementation.
5. Submit a pull request.

---

## 📜 License

This project is distributed under the MIT License. See the `LICENSE` file for details.

---

## 👨‍💻 Author

**Abhinandan Babu Munnoli**

Computer Science & Engineering

Interested in Artificial Intelligence, Machine Learning, Full-Stack Development and Intelligent Systems.

\<p align="center">   \<strong>DocuMind — Your Documents. Your Knowledge. Your AI.\</strong> \</p>

\<p align="center">   If you find this project interesting, consider giving the repository a ⭐ \</p>
