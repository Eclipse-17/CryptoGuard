#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/backend"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt
echo "CryptoGuard berjalan di http://127.0.0.1:8000"
exec uvicorn main:app --port 8000
