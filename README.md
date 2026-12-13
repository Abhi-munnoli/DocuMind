# ✨ DocuMind — AI-Powered Document Intelligence Assistant

\<p align="center">
&#x20; \<img src="docs/screenshots/06-dashboard.png" alt="DocuMind Dashboard" width="100%">
\</p>

\<h3 align="center">Transform Your Documents Into an Intelligent Knowledge Base\</h3>

\<p align="center">
&#x20; An AI-powered document intelligence platform that lets you upload, search, understand and interact with your documents using local Large Language Models.
\</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" alt="Python">   \<img src="[https://img.shields.io/badge/React-TypeScript-3178C6?style=for-the-badge&logo=react&logoColor=white](https://img.shields.io/badge/React-TypeScript-3178C6?style=for-the-badge\&logo=react\&logoColor=white)" alt="React">   \<img src="[https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge\&logo=fastapi\&logoColor=white)" alt="FastAPI">   \<img src="[https://img.shields.io/badge/Ollama-Local_AI-black?style=for-the-badge](https://img.shields.io/badge/Ollama-Local_AI-black?style=for-the-badge)" alt="Ollama"> \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/RAG-Hybrid_Retrieval-8B5CF6?style=for-the-badge](https://img.shields.io/badge/RAG-Hybrid_Retrieval-8B5CF6?style=for-the-badge)" alt="RAG">   \<img src="[https://img.shields.io/badge/FAISS-Vector_Search-00A6D6?style=for-the-badge](https://img.shields.io/badge/FAISS-Vector_Search-00A6D6?style=for-the-badge)" alt="FAISS">   \<img src="[https://img.shields.io/badge/AI-Offline_Ready-22C55E?style=for-the-badge](https://img.shields.io/badge/AI-Offline_Ready-22C55E?style=for-the-badge)" alt="Offline AI"> \</p>

---

## 🚀 Overview

**DocuMind** is an AI-powered document intelligence assistant designed to transform static documents into an interactive and searchable knowledge base.

Users can upload PDF, DOCX and TXT documents, ask questions in natural language, retrieve relevant information and receive context-grounded answers with supporting source citations.

Built using a **Retrieval-Augmented Generation (RAG)** architecture, DocuMind combines semantic search, BM25 keyword retrieval, cross-encoder reranking and locally hosted language models.

Unlike conventional AI chat applications, DocuMind focuses on answering questions using evidence retrieved from the user's uploaded documents.

**Ask questions. Retrieve evidence. Get answers grounded in your documents.**

## 🖥️ Application Screenshots

Explore the DocuMind application and its major interfaces.

### 01. Overview Dashboard

\<p align="center">   \<img src="docs/screenshots/06-dashboard.png" alt="DocuMind Overview Dashboard" width="100%"> \</p>

\<p align="center">\<em>Centralized dashboard for document management, processing status and AI workspace access.\</em>\</p>

### 02. Document Management

\<p align="center">   \<img src="docs/screenshots/04-document-management.png" alt="DocuMind Document Management" width="100%"> \</p>

\<p align="center">\<em>Upload, organize, search and manage documents in your knowledge base.\</em>\</p>

### 03. Document Upload Interface

\<p align="center">   \<img src="docs/screenshots/05-upload-interface.png" alt="DocuMind Document Upload" width="100%"> \</p>

\<p align="center">\<em>Simple document selection and upload interface.\</em>\</p>

### 04. AI Assistant Workspace

\<p align="center">
&#x20; \<img src="docs/screenshots/03-ai-assistant.png" alt="DocuMind AI Assistant" width="100%">
\</p>

\<p align="center">\<em>Interactive AI assistant for asking questions across uploaded documents.\</em>\</p>

### 05. Document-Based Question Answering

\<p align="center">
&#x20; \<img src="docs/screenshots/01-ai-chat-security.png" alt="DocuMind Security Question Answer" width="100%">
\</p>

\<p align="center">\<em>AI-generated responses with supporting document references and page citations.\</em>\</p>

### 06. Additional AI Conversation

\<p align="center">
&#x20; \<img src="docs/screenshots/02-ai-chat-cost.png" alt="DocuMind Cost Question Answer" width="100%">
\</p>

\<p align="center">\<em>Retrieving specific information and answering questions from uploaded documents.\</em>\</p>

---

## 🎯 Key Features

| Feature                   | Description                                                 |
| ------------------------- | ----------------------------------------------------------- |
| 📄 Document Upload        | Upload PDF, DOCX and TXT documents.                         |
| 🧠 AI-Powered Q&A         | Ask natural-language questions about uploaded documents.    |
| 🔍 Semantic Search        | Retrieve relevant information using contextual meaning.     |
| ⚡ Hybrid Retrieval        | Combine semantic search with BM25 keyword retrieval.        |
| 🎯 Intelligent Reranking  | Improve retrieval relevance using a cross-encoder.          |
| 📚 Source Citations       | Display document names and page references with answers.    |
| 💬 Conversation History   | Maintain and revisit previous conversations.                |
| 🛡️ Hallucination Control | Abstain when sufficient supporting evidence is unavailable. |
| 🔒 Local AI Processing    | Generate answers using a locally hosted language model.     |
| 📊 Document Management    | Track uploaded documents and processing status.             |
| 🌙 Dark Theme             | Modern and responsive user interface.                       |
| 🔄 Persistent Indexing    | Store and reload document indexes.                          |

---

## 🏗️ System Architecture

DocuMind follows a Retrieval-Augmented Generation architecture that combines document processing, hybrid information retrieval and local AI-based answer generation.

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

### 🔄 How It Works

1. **Document Upload:** Users upload supported documents through the React frontend.
2. **Text Extraction:** PyMuPDF and python-docx extract document content.
3. **Text Chunking:** Extracted content is divided into smaller searchable chunks.
4. **Embedding Generation:** BGE converts document chunks into semantic vector representations.
5. **Vector Indexing:** FAISS stores document embeddings for similarity search.
6. **Keyword Indexing:** BM25 creates a keyword-based retrieval index.
7. **Hybrid Retrieval:** Semantic and keyword search retrieve relevant document chunks.
8. **Reranking:** A cross-encoder reranks retrieved chunks based on relevance.
9. **Answer Generation:** The local Llama model generates an answer using retrieved evidence.
10. **Source Citation:** DocuMind provides supporting document references and page numbers.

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

### Artificial Intelligence and Machine Learning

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

### Monitoring and Visualization

- psutil
- Plotly

---

## 🧠 AI Models and Their Roles

| Model / Technology                   | Purpose                                    |
| ------------------------------------ | ------------------------------------------ |
| Llama 3.2 3B                         | Local language model for answer generation |
| BAAI/bge-small-en-v1.5               | Semantic embedding generation              |
| cross-encoder/ms-marco-MiniLM-L-6-v2 | Search result reranking                    |
| BM25                                 | Keyword-based retrieval                    |
| FAISS                                | Vector similarity search                   |

---

## ⚙️ Installation and Setup

### Prerequisites

Install the following software:

- Python 3.11
- Node.js and npm
- Ollama
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/DocuMind.git

cd DocuMind
```

### 2. Backend Setup

Create a Python virtual environment:

```powershell
py -3.11 -m venv .venv

.\.venv\Scripts\Activate.ps1
```

Install backend dependencies:

```powershell
pip install -r requirements.txt
```

Create your environment configuration:

```powershell
Copy-Item .env.example .env
```

Configure the required environment variables and local model paths in `.env`.

### 3. Set Up Ollama

Install Ollama and download the language model:

```bash
ollama pull llama3.2:3b
```

Start the Ollama service:

```bash
ollama serve
```

Ensure the embedding and reranking models are also downloaded and configured locally.

### 4. Start the Backend

From the project root directory:

```powershell
py -3.11 -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Backend URL:

`http://localhost:8000`

API documentation:

`http://localhost:8000/docs`

### 5. Start the Frontend

Open another terminal:

```powershell
cd frontend

npm install

npm run dev
```

Frontend URL:

`http://localhost:5173`

---

## 📌 How to Use DocuMind

1. Open the DocuMind web application.
2. Navigate to the Documents section.
3. Upload a PDF, DOCX or TXT document.
4. Wait for document processing and indexing to complete.
5. Open the AI Assistant.
6. Ask questions related to your uploaded documents.
7. Review the generated answers and supporting source citations.
8. Ask follow-up questions to explore the document further.

---

## 🔐 Privacy and Offline Capability

DocuMind is designed around local AI processing.

- Ollama runs the language model locally.
- Embeddings and reranking can use locally stored model files.
- FAISS supports local vector indexing.
- SQLite provides local metadata storage.
- The configured RAG workflow can operate without external AI API calls.

**Offline requirement:** Internet access is required during initial installation and model downloads. After all required dependencies and models are installed, the configured local AI workflow can operate offline.

Actual offline operation depends on the application configuration and availability of all required local resources.

---

## 🧪 Testing and Validation

The project includes validation of important application components.

| Component           | Validation                             |
| ------------------- | -------------------------------------- |
| Backend             | Automated API and service tests        |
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
- Support for additional document formats.
- Role-based access control.
- Advanced retrieval evaluation and analytics.
- Enterprise deployment capabilities.

---

## 🤝 Contributing

Contributions, suggestions and bug reports are welcome.

1. Fork the repository.
2. Create a new feature branch.
3. Implement your changes.
4. Test your implementation.
5. Submit a pull request.

---

## 📜 License

This project is intended to be distributed under the MIT License. See the `LICENSE` file for details.

---

## 👨‍💻 Author

**Abhinandan Babu Munnoli**

Computer Science & Engineering

Interested in Artificial Intelligence, Machine Learning, Full-Stack Development and Intelligent Systems.

---

\<p align="center">
&#x20; \<strong>DocuMind — Your Documents. Your Knowledge. Your AI.\</strong>
\</p>

\<p align="center">
&#x20; If you find this project interesting, consider giving the repository a ⭐
\</p>
