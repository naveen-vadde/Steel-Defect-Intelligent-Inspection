#!/usr/bin/env bash
# One-command demo (Linux/macOS): installs deps, seeds, starts backend + frontend.
set -e
cd "$(dirname "$0")/.."
[ -f .env ] || cp .env.example .env
pip install -r backend/requirements.txt
python -m backend.seed
(cd frontend && npm install && npm run dev) &
python -m uvicorn backend.app.main:app --port 8000
