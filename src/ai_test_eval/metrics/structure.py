import json
from typing import Any

from ai_test_eval.schemas import MetricResult


REQUIRED_FIELDS = (
    "id",
    "title",
    "preconditions",
    "steps",
    "expected_result",
    "priority",
    "type",
)


def parse_ai_output(ai_output: str) -> list[dict[str, Any]]:
    try:
        parsed = json.loads(ai_output)
    except (json.JSONDecodeError, TypeError):
        return []
    if not isinstance(parsed, list):
        return []
    return [item for item in parsed if isinstance(item, dict)]


def is_valid_ai_output(ai_output: str) -> bool:
    try:
        parsed = json.loads(ai_output)
    except (json.JSONDecodeError, TypeError):
        return False
    return isinstance(parsed, list) and all(isinstance(item, dict) for item in parsed)


def evaluate_structure(ai_output: str) -> MetricResult:
    cases = parse_ai_output(ai_output)
    if not cases:
        return MetricResult(0.0, {"reason": "AI output is not a valid JSON array."})

    missing: list[dict[str, str]] = []
    passed_checks = 0
    for case in cases:
        for field in REQUIRED_FIELDS:
            if field in case and case[field] not in (None, "", []):
                passed_checks += 1
            else:
                missing.append(
                    {"case_id": str(case.get("id", "UNKNOWN")), "missing_field": field}
                )

    total_checks = len(cases) * len(REQUIRED_FIELDS)
    return MetricResult(
        round(passed_checks / total_checks, 4),
        {"case_count": len(cases), "missing": missing},
    )
