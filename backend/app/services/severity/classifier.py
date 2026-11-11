"""Severity classification. DEMO RULE-BASED: transparent, configurable in configs/classes.json.
Replace RuleBasedSeverity with a trained model by implementing SeverityClassifier."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from backend.app.core.config import get_settings

LEVELS = ["low", "medium", "high", "critical"]


def level_rank(level: str) -> int:
    return LEVELS.index(level) if level in LEVELS else -1


@dataclass
class SeverityResult:
    level: str
    reason: str
    points: int


class SeverityClassifier(ABC):
    method = "UNKNOWN"

    @abstractmethod
    def classify(self, class_name: str, confidence: float, area_ratio: float, total_defects: int) -> SeverityResult: ...


def _bucket(value: float, table: list) -> int:
    for limit, pts in table:
        if value < limit:
            return pts
    return table[-1][1]


class RuleBasedSeverity(SeverityClassifier):
    method = "DEMO RULE-BASED"

    def classify(self, class_name, confidence, area_ratio, total_defects):
        s = get_settings()
        rules = s.class_config["severity_rules"]
        cls = s.class_by_name(class_name)
        a = _bucket(area_ratio, rules["area_ratio_points"])
        c = _bucket(confidence, rules["confidence_points"])
        n = _bucket(total_defects, rules["count_points"])
        w = cls.severity_weight if cls else 1
        total = a + c + n + w
        level = "critical"
        for limit, name in rules["level_thresholds"]:
            if total <= limit:
                level = name
                break
        reason = (f"area {area_ratio*100:.2f}% of image (+{a}), confidence {confidence:.2f} (+{c}), "
                  f"{total_defects} defect(s) (+{n}), class weight (+{w}) = {total} points")
        return SeverityResult(level, reason, total)


def highest(levels: list[str]) -> str:
    return max(levels, key=level_rank) if levels else "none"


def quality_from(highest_level: str) -> tuple[str, str]:
    """Return (quality_status, verdict). Demo mapping, not an industrial standard."""
    return {
        "none": ("Excellent", "PASS"),
        "low": ("Good", "PASS"),
        "medium": ("Warning", "REVIEW"),
        "high": ("Warning", "REVIEW"),
        "critical": ("Critical", "FAIL"),
    }.get(highest_level, ("Good", "PASS"))
