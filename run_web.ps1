# Start local web UI + API
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$env:PYTHONPATH = Join-Path $Root "src"
if (-not (Test-Path ".\venv")) { python -m venv venv }
.\venv\Scripts\pip install -q -r requirements.txt
Write-Host "Open http://localhost:8000"
.\venv\Scripts\uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
