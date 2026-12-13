$ErrorActionPreference = "Stop"
$python = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Backend virtual environment not found. Run the setup instructions in README.md first."
}
& $python -c "import sys; sys.path.insert(0, 'backend'); from app.database.session import init_db; init_db()"
if ($LASTEXITCODE -ne 0) { throw "Database initialization failed." }
