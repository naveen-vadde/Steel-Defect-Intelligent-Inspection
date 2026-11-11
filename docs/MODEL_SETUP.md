# Model setup

| Mode | `.env` | Needs a model? |
|---|---|---|
| Demo | `DETECTION_MODE=mock` | No. `MockDetector` produces simulated detections labelled DEMO. |
| Real | `DETECTION_MODE=real` | Yes: your trained weights. |

## Place your trained weights
```
models/production/sdf-yolov8/best.pt
```
(`models/production/` is git-ignored. `models/demo/` is reserved for example/mock assets.)

## Configure
```
DETECTION_MODE=real
MODEL_PATH=models/production/sdf-yolov8/best.pt
MODEL_NAME=SDF-YOLOv8
MODEL_VERSION=1.0.0        # your own version label, stored with every inspection
CONFIDENCE_THRESHOLD=0.25
IOU_THRESHOLD=0.45
DEVICE=auto                # auto | cpu | 0
```
Install the inference dependencies: `pip install ultralytics torch torchvision`. Restart the backend. **Settings > Model status** and `GET /api/v1/system/config` show whether the file was found.

## Custom SDF-YOLOv8 modules
If the network contains custom layers, make them importable (e.g. install your package) and adapt `SDFYOLOv8Detector` in `backend/app/services/detection/yolo.py`. Any detector only has to implement `BaseDetector.predict(image, conf, iou) -> list[RawDetection]`.

## What changes with the real model
* Results are labelled `REAL` instead of `DEMO`; the model name/version are stored per inspection.
* XAI switches from "DEMO / SIMULATED" to "MODEL DERIVED" (built from the real detections, no heatmap). Implement a CAM method in `services/xai/explainer.py` and return `MODEL GENERATED` when you add one.
* Severity is still "DEMO RULE-BASED" until you replace `RuleBasedSeverity` with a validated classifier.
