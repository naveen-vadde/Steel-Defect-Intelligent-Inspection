# Steel Defect Intelligent Inspection Platform

A full-stack inspection system built around the research direction **SDF-YOLOv8: A Lightweight and Robust Object Detection Network for Small Industrial Surface Defects**. It runs end-to-end in **demo mode** today (no trained model or dataset needed) and is structured so you can swap in your original dataset and trained model through configuration.

> Demo mode output (images, detections, severity, XAI, dashboard numbers) is **simulated and labelled DEMO**. No accuracy, mAP, FPS or dataset figures are claimed anywhere.

## 1. Features
Upload inspection · image enhancement with before/after slider · detection with boxes/confidence · rule-based severity (LOW..CRITICAL) · explainability panel (clearly labelled simulated/derived) · live camera inspection with upload fallback · dashboard (KPIs, defect/severity distribution, trends, quality score) · searchable history with filters/pagination · inspection details · analytics · PDF reports · JWT auth · light/dark theme · dataset preparation, training and evaluation scripts · tests · Docker.

## 2. Quick start (demo)

Requirements: Python 3.10+ and Node 18+.

```bash
cp .env.example .env                       # Windows: copy .env.example .env
pip install -r backend/requirements.txt
python -m backend.seed                     # creates demo DB + 48 demo inspections (safe to re-run)
python -m uvicorn backend.app.main:app --port 8000     # terminal 1

cd frontend && npm install && npm run dev               # terminal 2
```
Open **http://localhost:5173** → click **Continue with demo account**, or sign in with:

| | |
|---|---|
| Email | `demo@steel-inspect.local` |
| Password | `demo-pass-123` |

(Development credentials from `.env`: `DEMO_USER_EMAIL`, `DEMO_USER_PASSWORD`. Never use them in production.)
API docs: http://localhost:8000/docs · http://localhost:8000/redoc

One-command alternative: `scripts/run_demo.sh` (Linux/macOS) or `scripts\run_demo.bat` (Windows).

## 3. Using your original data and model
Full details: **docs/ORIGINAL_DATA_SETUP.md**, **docs/MODEL_SETUP.md**, and `STEEL_DEFECT_PLATFORM_DATA_AND_SETUP_GUIDE.docx`.

```
your dataset -> data/original/{images,labels}   (YOLO format)
python -m ml.training.prepare_dataset           # validate + split -> data/processed/
pip install ultralytics torch
python -m ml.training.train --model yolov8n.pt --epochs 100 --install   # -> models/production/sdf-yolov8/best.pt
python -m ml.evaluation.evaluate                # real metrics on your test split
```
Create a login for that mode (the seed only runs in demo mode): `python -m backend.create_user --email you@company.com --name "Your Name" --role admin`.
Then in `.env`: `DATA_MODE=research`, `DATA_ROOT=./data/original`, `DETECTION_MODE=real`, `MODEL_PATH=models/production/sdf-yolov8/best.pt`, and restart.
Class mapping lives in `configs/classes.json` (verify it matches your labels).

## 4. Project layout
```
backend/app/{api,core,db,models,schemas,services/{detection,enhancement,xai,camera,severity,dashboard,reports}}
backend/{seed.py,demo_data.py,tests/}   frontend/src/{pages,components,layouts,context,hooks,services,styles}
data/{demo,original,processed}  models/{demo,production}  ml/{training,evaluation,inference,preprocessing}
configs/classes.json  docs/  scripts/  docker-compose.yml
```

## 5. Testing
```bash
python -m pytest                 # 23 backend tests (API, services, dataset validation, PDF)
cd frontend && npm test          # upload -> inspect -> result flow
```

## 6. Camera mode
`/live-inspection`: Start camera, Capture frame, Inspect frame, optional Auto-inspect, Inspect and save. Browsers allow camera access only on `localhost` or HTTPS. If permission is denied or no camera exists you get a clear message and an image-upload fallback.

## 7. PDF reports
`GET /api/v1/reports/{inspection_id}` or the Report buttons in History/Details/Reports.

## 8. Production notes
See docs/DEPLOYMENT.md (strong `JWT_SECRET`, PostgreSQL, HTTPS, real users, `ALLOW_DEMO_LOGIN=false`). Docker: `docker compose up --build`.

## 9. Limitations
* Mock detector, rule-based severity and simulated XAI are placeholders.
* Real-model XAI heatmaps (Grad-CAM) are not implemented; only detection-derived explanations.
* Real-model inference, training and the Docker/PostgreSQL stack are provided but were not exercised here (no trained model, GPU, or Docker daemon available during the build).
* No migrations (tables auto-created), no user-management UI, no rate limiting.

## 10. Research notes
See docs/research-background.md. Experimental results: **Not evaluated**.
