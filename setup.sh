#!/usr/bin/env bash
set -e
export DATABASE_URL="${DATABASE_URL:-postgresql://wallet:wallet@localhost:5432/wallet}"
pip install -q -r requirements.txt
python scripts/seed.py
echo "Setup done. Start API with: uvicorn app.main:app --host 0.0.0.0 --port 8000"
