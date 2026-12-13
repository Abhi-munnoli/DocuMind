# ✨ DocuMind

### AI-Powered Document Intelligence Assistant

\<p align="center">   \<img src="docs/screenshots/06-dashboard.png" alt="DocuMind Dashboard" width="100%"> \</p>

\<p align="center">   \<strong>Transform your documents into an intelligent, searchable knowledge base.\</strong> \</p>

\<p align="center">   Ask questions. Discover insights. Get evidence-backed answers. \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" alt="Python">   \<img src="[https://img.shields.io/badge/React-TypeScript-3178C6?style=for-the-badge&logo=react&logoColor=white](https://img.shields.io/badge/React-TypeScript-3178C6?style=for-the-badge\&logo=react\&logoColor=white)" alt="React">   \<img src="[https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge\&logo=fastapi\&logoColor=white)" alt="FastAPI">   \<img src="[https://img.shields.io/badge/Ollama-Local_AI-black?style=for-the-badge](https://img.shields.io/badge/Ollama-Local_AI-black?style=for-the-badge)" alt="Ollama"> \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/RAG-Hybrid_Retrieval-8B5CF6?style=for-the-badge](https://img.shields.io/badge/RAG-Hybrid_Retrieval-8B5CF6?style=for-the-badge)" alt="RAG">   \<img src="[https://img.shields.io/badge/FAISS-Vector_Search-00A6D6?style=for-the-badge](https://img.shields.io/badge/FAISS-Vector_Search-00A6D6?style=for-the-badge)" alt="FAISS">   \<img src="[https://img.shields.io/badge/OFFLINE-Ready-22C55E?style=for-the-badge](https://img.shields.io/badge/OFFLINE-Ready-22C55E?style=for-the-badge)" alt="Offline Ready"> \</p>

---

## 🚀 Overview

**DocuMind** is an AI-powered document intelligence platform that transforms static documents into an interactive knowledge base.

Upload your documents, ask questions in natural language, and receive intelligent answers supported by relevant document content and source citations.

Powered by **Retrieval-Augmented Generation (RAG)**, DocuMind combines semantic search, BM25 keyword retrieval, cross-encoder reranking and locally hosted Large Language Models.

Unlike conventional cloud-dependent AI assistants, DocuMind is designed to perform its core AI workflow locally, supporting offline document intelligence after initial setup.

> **Your Documents. Your Knowledge. Your AI.**

---

## 📸 Application Showcase

Explore the DocuMind interface and its major capabilities.

### 01. Dashboard

\<p align="center">
&#x20; \<img src="docs/screenshots/06-dashboard.png" width="100%" alt="DocuMind Dashboard">
\</p>

### 02. Document Upload

\<p align="center">
&#x20; \<img src="docs/screenshots/05-upload-interface.png" width="100%" alt="Document Upload">
\</p>

### 03. Document Management

\<p align="center">
&#x20; \<img src="docs/screenshots/04-document-management.png" width="100%" alt="Document Management">
\</p>

### 04. AI Assistant

\<p align="center">
&#x20; \<img src="docs/screenshots/03-ai-assistant.png" width="100%" alt="AI Assistant">
\</p>

### 05. AI Chat – Cost Analysis

\<p align="center">
&#x20; \<img src="docs/screenshots/02-ai-chat-cost.png" width="100%" alt="AI Chat Cost Analysis">
\</p>

### 06. AI Chat – Security

\<p align="center">
&#x20; \<img src="docs/screenshots/01-ai-chat-security.png" width="100%" alt="AI Chat Security">
\</p>

---

## ⭐ Key Features

| Feature                   | Description                                                 |
| ------------------------- | ----------------------------------------------------------- |
| 📄 Document Upload        | Upload PDF, DOCX and TXT files.                             |
| 🧠 AI-Powered Q&A         | Ask questions using natural language.                       |
| 🔍 Semantic Search        | Find information based on contextual meaning.               |
| ⚡ Hybrid Retrieval        | Combine semantic search with BM25 keyword retrieval.        |
| 🎯 Intelligent Reranking  | Improve relevance using a cross-encoder.                    |
| 📚 Source Citations       | Display document names and page references.                 |
| 💬 Conversation History   | Maintain and revisit previous conversations.                |
| 🛡️ Hallucination Control | Abstain when sufficient supporting evidence is unavailable. |
| 🔒 Local AI Processing    | Generate answers using locally hosted models.               |
| 📊 Document Management    | Track uploaded documents and processing status.             |
| 🌙 Modern Interface       | Dark-themed, responsive user experience.                    |
| 🔄 Persistent Indexing    | Save and reload document indexes.                           |

---

## 🏗️ System Architecture

DocuMind uses a Retrieval-Augmented Generation architecture to retrieve relevant document information before generating answers.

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

### 🔄 How DocuMind Works

1. **Upload:** The user uploads a PDF, DOCX or TXT document.
2. **Extraction:** Document content is extracted using appropriate processing libraries.
3. **Chunking:** Extracted content is divided into searchable sections.
4. **Embedding:** BGE converts text chunks into semantic vectors.
5. **Indexing:** FAISS stores vector representations.
6. **Keyword Search:** BM25 builds a keyword-based retrieval index.
7. **Hybrid Retrieval:** Relevant content is retrieved using semantic and keyword search.
8. **Reranking:** A cross-encoder improves the relevance of retrieved content.
9. **AI Generation:** Llama 3.2 generates an answer using the retrieved context.
10. **Citation:** Supporting document references and page numbers are returned.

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

### Artificial Intelligence & Machine Learning

- Ollama
- Llama 3.2 3B
- BAAI/bge-small-en-v1.5
- cross-encoder/ms-marco-MiniLM-L-6-v2

### Retrieval & Document Processing

- FAISS CPU
- BM25
- PyMuPDF
- python-docx
- Tesseract OCR

### Monitoring & Visualization

- psutil
- Plotly

---

## 🧠 AI Models and Their Responsibilities

| Model / Technology     | Purpose                       |
| ---------------------- | ----------------------------- |
| Llama 3.2 3B           | Local AI answer generation    |
| BAAI/bge-small-en-v1.5 | Semantic embedding generation |
| Cross-Encoder MiniLM   | Search result reranking       |
| BM25                   | Keyword-based retrieval       |
| FAISS                  | Vector similarity search      |

---

## 🔐 Privacy & Offline AI Capability

DocuMind is designed around locally executed AI processing.

- Local LLM inference through Ollama.
- Locally stored embedding and reranking models.
- Local vector indexing using FAISS.
- Local metadata storage using SQLite.
- No external AI API is required by the configured RAG workflow.

**Offline operation:** An internet connection is required initially to install dependencies and download models. Once all required resources are available locally and the application is configured correctly, its core document question-answering workflow can operate without internet access.

---

## ⚙️ Installation & Setup

### Prerequisites

Install the following:

- Python 3.11
- Node.js and npm
- Ollama

### 1. Clone the Repository

```bash
git clone https://github.com/Abhi-munnoli/DocuMind.git
cd DocuMind
```

### 2. Backend Setup

Create and activate a virtual environment:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Create your environment configuration:

```powershell
Copy-Item .env.example .env
```

Configure the required environment variables and local model paths in `.env`.

### 3. Configure Ollama

Install Ollama and download the language model:

```bash
ollama pull llama3.2:3b
```

Start Ollama:

```bash
ollama serve
```

Ensure that the embedding and reranking models are also downloaded and configured locally.

### 4. Start the Backend

From the project root:

```powershell
py -3.11 -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Backend: `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

### 5. Start the Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`

---

## 📌 How to Use DocuMind

1. Open the application in your browser.
2. Navigate to the Documents section.
3. Upload a PDF, DOCX or TXT document.
4. Wait for document processing and indexing.
5. Open the AI Assistant.
6. Ask questions related to your uploaded documents.
7. Review answers and supporting source citations.
8. Ask follow-up questions to explore the document further.

---

## 🧪 Testing & Validation

The project includes validation of the following components:

| Component           | Validation                             |
| ------------------- | -------------------------------------- |
| Backend             | API and service tests                  |
| Frontend            | Component tests and production build   |
| Document Processing | PDF extraction and chunking            |
| Embeddings          | Local semantic embedding generation    |
| FAISS               | Index creation, persistence and reload |
| BM25                | Keyword-based retrieval                |
| Hybrid Retrieval    | Combined semantic and keyword search   |
| Reranking           | Cross-encoder relevance ranking        |
| AI Generation       | Local Ollama inference                 |
| RAG Pipeline        | End-to-end document question answering |
| Citations           | Source and page-reference validation   |
| Abstention          | Unsupported-question handling          |

---

## 🚧 Future Enhancements

- Advanced OCR for scanned documents.
- Multi-document comparison.
- Intelligent document summarization.
- Multi-language document understanding.
- Advanced metadata filtering.
- Improved conversational memory.
- Additional document format support.
- Role-based access control.
- Advanced retrieval evaluation and analytics.
- Enterprise deployment capabilities.

---

## 🤝 Contributing

Contributions, suggestions and bug reports are welcome!

1. Fork this repository.
2. Create a feature branch.
3. Implement your changes.
4. Test your implementation.
5. Submit a pull request.

---

## 📜 License

This project is intended to be distributed under the MIT License. Refer to the `LICENSE` file for the applicable terms.

---

## 👨‍💻 Author

\<p align="center">   \<strong>Abhinandan Babu Munnoli\</strong>\<br>   Computer Science & Engineering \</p>

\<p align="center">   Interested in Artificial Intelligence, Machine Learning, Full-Stack Development and Intelligent Systems. \</p>

---

\<p align="center">
&#x20; \<strong>✨ DocuMind — Your Documents. Your Knowledge. Your AI. ✨\</strong>
\</p>

\<p align="center">
&#x20; If you find this project interesting, consider giving it a ⭐ on GitHub!
\</p>
