from typing import Any

from ai_test_eval.metrics.coverage import evaluate_coverage_v2
from ai_test_eval.metrics.executability import evaluate_executability
from ai_test_eval.metrics.hallucination import evaluate_hallucination
from ai_test_eval.metrics.risk import evaluate_risk_coverage
from ai_test_eval.metrics.structure import (
    evaluate_structure,
    is_valid_ai_output,
    parse_ai_output,
)
from ai_test_eval.schemas import EvaluationResult


DEFAULT_WEIGHTS = {
    "structure": 0.20,
    "coverage": 0.35,
    "executability": 0.20,
    "risk": 0.15,
    "hallucination": 0.10,
}

FAILURE_TYPES = (
    "invalid_ai_output",
    "low_coverage",
    "hallucination",
    "score_below_threshold",
    "low_executability",
    "low_risk_coverage",
)


def evaluate_sample(
    sample: dict[str, Any], weights: dict[str, float] | None = None
) -> EvaluationResult:
    weights = weights or DEFAULT_WEIGHTS
    golden = sample["golden"]
    ai_output = sample["ai_output"]

    valid_ai_output = is_valid_ai_output(ai_output)
    structure = evaluate_structure(ai_output)
    coverage = evaluate_coverage_v2(ai_output, golden["coverage_items"])
    executability = evaluate_executability(ai_output)
    risk = evaluate_risk_coverage(ai_output, sample.get("risk_tags", []))
    hallucination = evaluate_hallucination(ai_output, golden.get("forbidden_terms", []))

    cases = parse_ai_output(ai_output)
    min_case_count = golden.get("min_case_count", 1)
    case_count_penalty = min(1.0, len(cases) / min_case_count)
    metric_scores = {
        "structure": structure.score,
        "coverage": coverage.score,
        "executability": executability.score,
        "risk": risk.score,
        "hallucination": hallucination.score,
    }
    raw_score = sum(metric_scores[name] * weights[name] for name in metric_scores)
    overall_score = round(raw_score * case_count_penalty, 4)

    thresholds = {
        "overall_score": float(golden.get("quality_threshold", 0.7)),
        "coverage": float(golden.get("min_coverage", 0.8)),
        "executability": float(golden.get("min_executability", 0.8)),
        "risk": float(golden.get("min_risk_coverage", 0.8)),
    }
    gate_checks = {
        "valid_ai_output": valid_ai_output,
        "coverage": coverage.score >= thresholds["coverage"],
        "hallucination": not hallucination.details["findings"],
        "overall_score": overall_score >= thresholds["overall_score"],
        "executability": executability.score >= thresholds["executability"],
        "risk": risk.score >= thresholds["risk"],
    }

    failure_types: list[str] = []
    if not gate_checks["valid_ai_output"]:
        failure_types.append("invalid_ai_output")
    if not gate_checks["coverage"]:
        failure_types.append("low_coverage")
    if not gate_checks["hallucination"]:
        failure_types.append("hallucination")
    if not gate_checks["overall_score"]:
        failure_types.append("score_below_threshold")
    if not gate_checks["executability"]:
        failure_types.append("low_executability")
    if not gate_checks["risk"]:
        failure_types.append("low_risk_coverage")

    passed = not failure_types
    return EvaluationResult(
        sample_id=sample["id"],
        passed=passed,
        failure_types=failure_types,
        overall_score=overall_score,
        metric_scores=metric_scores,
        quality_gate={
            "passed": passed,
            "thresholds": thresholds,
            "checks": gate_checks,
        },
        details={
            "case_count": len(cases),
            "min_case_count": min_case_count,
            "case_count_penalty": round(case_count_penalty, 4),
            "structure": structure.details,
            "coverage": coverage.details,
            "executability": executability.details,
            "risk": risk.details,
            "hallucination": hallucination.details,
        },
    )
