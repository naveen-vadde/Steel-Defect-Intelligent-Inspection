@echo off
REM One-command demo (Windows). Run from the project root: scripts\run_demo.bat
if not exist .env copy .env.example .env
pip install -r backend\requirements.txt
python -m backend.seed
start "frontend" cmd /k "cd frontend && npm install && npm run dev"
python -m uvicorn backend.app.main:app --port 8000
