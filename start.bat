@echo off
cd /d "%~dp0backend"
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
pip install -q -r requirements.txt
echo CryptoGuard berjalan di http://127.0.0.1:8000
uvicorn main:app --port 8000
