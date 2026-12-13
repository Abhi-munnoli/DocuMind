param(
    [string]$OllamaModel = "llama3.2:3b"
)

$ErrorActionPreference = "Stop"

& docker compose exec -T ollama ollama pull $OllamaModel
if ($LASTEXITCODE -ne 0) {
    throw "Ollama model download failed. Start the Docker Compose stack first."
}

$python = "import os; from sentence_transformers import SentenceTransformer, CrossEncoder; SentenceTransformer(os.environ['DOCUMIND_EMBEDDING_MODEL']); model=os.environ.get('DOCUMIND_RERANKER_MODEL'); CrossEncoder(model) if model else None"
& docker compose exec -T api python -c $python
if ($LASTEXITCODE -ne 0) {
    throw "Embedding or reranker model download failed."
}
