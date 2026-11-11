import numpy as np

from backend.app.services.detection.base import RawDetection
from backend.app.services.detection.mock import MockDetector
from backend.app.services.enhancement.pipeline import EnhancementConfig, EnhancementPipeline
from backend.app.services.inspection_service import enrich_detections, summarize
from backend.app.services.severity.classifier import RuleBasedSeverity, highest, quality_from


def _img():
    return (np.random.default_rng(1).random((200, 200, 3)) * 255).astype(np.uint8)


def test_mock_detector_deterministic():
    img, d = _img(), MockDetector()
    a, b = d.predict(img, 0.25, 0.45), d.predict(img, 0.25, 0.45)
    assert [(x.class_name, x.confidence) for x in a] == [(x.class_name, x.confidence) for x in b]


def test_mock_threshold_filters():
    assert MockDetector().predict(_img(), 0.99, 0.45) == []


def test_enhancement_keeps_original():
    img = _img()
    before = img.copy()
    out = EnhancementPipeline().apply(img, EnhancementConfig(resize_max=100))
    assert np.array_equal(img, before) and max(out.shape[:2]) == 100


def test_severity_grows_with_area():
    c = RuleBasedSeverity()
    small = c.classify("scratches", 0.6, 0.001, 1)
    big = c.classify("scratches", 0.95, 0.2, 5)
    assert small.level == "low" and big.level == "critical" and "points" in big.reason


def test_enrich_clips_and_summarizes():
    d = enrich_detections([RawDetection(0, "crazing", 0.9, -10, -10, 50, 50)], (100, 100, 3), RuleBasedSeverity())
    assert d[0]["x1"] == 0 and d[0]["area"] == 2500
    s = summarize(d)
    assert s["total"] == 1 and s["verdict"] in {"PASS", "REVIEW", "FAIL"}


def test_quality_mapping():
    assert quality_from("none") == ("Excellent", "PASS") and quality_from("critical")[1] == "FAIL"
    assert highest(["low", "high", "medium"]) == "high"
