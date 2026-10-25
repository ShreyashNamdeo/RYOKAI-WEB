$ErrorActionPreference = "Stop"
if (!(Test-Path -Path ".venv")) {
    python -m venv .venv
}
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
if (!(Test-Path -Path ".env")) {
    Copy-Item -Path ".env.example" -Destination ".env"
}
$env:PYTHONPATH = "backend"
uvicorn app.main:app --reload --port 8000
