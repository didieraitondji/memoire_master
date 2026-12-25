Set-Location $PSScriptRoot\..\backend
if (-not (Test-Path .venv)) {
    python -m venv .venv
}
& .\.venv\Scripts\Activate.ps1
pip install -r requirements-min.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m app.main
