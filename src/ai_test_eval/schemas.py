from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class MetricResult:
    score: float
    details: dict[str, Any]


@dataclass
class EvaluationResult:
    sample_id: str
    passed: bool
    failure_types: list[str]
    overall_score: float
    metric_scores: dict[str, float]
    quality_gate: dict[str, Any]
    details: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
