# Architecture

```
React (Vite) ──HTTP /api/v1──> FastAPI routers ──> services ──> SQLAlchemy ──> SQLite / PostgreSQL
                                    │                │
                                    │                ├─ detection/   BaseDetector: MockDetector | YOLODetector | SDFYOLOv8Detector
                                    │                ├─ enhancement/ resize, normalise, CLAHE, denoise, sharpen, brightness
                                    │                ├─ severity/    SeverityClassifier: RuleBasedSeverity (DEMO)
                                    │                ├─ xai/         DemoExplainer | DetectionExplainer
                                    │                ├─ camera/      frame decode + session stats (separate from detection)
                                    │                ├─ dashboard/   aggregations from the DB
                                    │                └─ reports/     ReportLab PDF
                                    └─ images on disk: storage/uploads/<mode>/<INS-id>/
```

Pipeline per inspection: validate upload -> store original -> enhance (copy) -> detect -> severity per defect -> XAI -> annotated image -> persist -> dashboard/history/PDF.

Key decisions
* **Detector, severity and explainer are interfaces** selected by configuration; routes depend on the abstractions only.
* **Standard envelope**: `{success, message, data}` / `{success:false, message, error_code}`.
* **Isolation**: `DATA_MODE` selects DB file, upload folder and report folder. Every inspection stores its `data_source`.
* **Images on disk**, only relative paths in the DB; served through authenticated endpoints with path-traversal protection.
* **Auth**: bcrypt password hashes, JWT bearer tokens, admin-only delete.
* **PostgreSQL**: set `DATABASE_URL=postgresql+psycopg2://...` and `pip install psycopg2-binary`; tables are created on start (add Alembic migrations for production).
