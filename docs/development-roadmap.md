# Roadmap

Done: backend core, demo data, mock detector, severity rules, XAI architecture, camera inspection, PDF reports, auth, dashboard/history/details/analytics UI, dataset preparation + training/evaluation scripts, tests, Docker files.

Next (needs your data/model): 1) place dataset, run preparation; 2) train and evaluate SDF-YOLOv8; 3) install `best.pt`, `DETECTION_MODE=real`; 4) replace rule-based severity with a validated model; 5) implement Grad-CAM/EigenCAM explainer; 6) Alembic migrations, user management UI, object storage, rate limiting, HTTPS.
