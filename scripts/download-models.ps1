param(
    [string]$OllamaModel = "llama3.2:3b",
    [string]$EmbeddingModel = "BAAI/bge-small-en-v1.5",
    [string]$RerankerModel = "cross-encoder/ms-marco-MiniLM-L-6-v2"
)

$ErrorActionPreference = "Stop"

if (Get-Command ollama -ErrorAction SilentlyContinue) {
    ollama pull $OllamaModel
} else {
    throw "Ollama was not found. Install Ollama for Windows first, then rerun this script."
}

$python = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Create the backend virtual environment and install backend\requirements.txt before downloading embedding models."
}

@'
import os
from sentence_transformers import SentenceTransformer, CrossEncoder
SentenceTransformer(os.environ["DOCUMIND_EMBEDDING_MODEL"])
CrossEncoder(os.environ["DOCUMIND_RERANKER_MODEL"])
'@ | Set-Content -Encoding UTF8 (Join-Path $env:TEMP "documind_download_models.py")

$env:DOCUMIND_EMBEDDING_MODEL = $EmbeddingModel
$env:DOCUMIND_RERANKER_MODEL = $RerankerModel
try {
    & $python (Join-Path $env:TEMP "documind_download_models.py")
    if ($LASTEXITCODE -ne 0) { throw "Embedding/reranker model download failed with exit code $LASTEXITCODE." }
} finally {
    Remove-Item -LiteralPath (Join-Path $env:TEMP "documind_download_models.py") -ErrorAction SilentlyContinue
}
