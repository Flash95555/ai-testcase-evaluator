import json
from typing import Any

from ai_test_eval.metrics.structure import parse_ai_output
from ai_test_eval.schemas import MetricResult


def _normalize_forbidden_term(item: str | dict[str, Any]) -> tuple[str, str]:
    if isinstance(item, str):
        return item, "medium"
    return str(item["term"]), str(item.get("severity", "medium"))


def _field_text(value: Any) -> str:
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False).lower()
    return str(value).lower()


def evaluate_hallucination(
    ai_output: str, forbidden_terms: list[str | dict[str, Any]]
) -> MetricResult:
    cases = parse_ai_output(ai_output)
    normalized_terms = [_normalize_forbidden_term(item) for item in forbidden_terms]
    findings: list[dict[str, str]] = []

    for case in cases:
        case_id = str(case.get("id", "UNKNOWN"))
        for field, value in case.items():
            text = _field_text(value)
            for term, severity in normalized_terms:
                if term.lower() in text:
                    findings.append(
                        {
                            "term": term,
                            "case_id": case_id,
                            "field": field,
                            "severity": severity,
                        }
                    )

    matched_terms = {finding["term"] for finding in findings}
    score = (
        1.0
        if not normalized_terms
        else max(0.0, 1.0 - len(matched_terms) / len(normalized_terms))
    )
    return MetricResult(round(score, 4), {"findings": findings})
