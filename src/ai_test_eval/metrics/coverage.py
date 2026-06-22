import json
from typing import Any

from ai_test_eval.metrics.structure import parse_ai_output
from ai_test_eval.schemas import MetricResult


COVERAGE_FIELDS = ("preconditions", "steps", "expected_result")
NEGATION_PREFIXES = ("不", "未", "无", "非")


def _field_text(case: dict[str, Any], field: str) -> str:
    value = case.get(field, "")
    if isinstance(value, list):
        return " ".join(str(item) for item in value).lower()
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False).lower()
    return str(value).lower()


def _contains_keyword(text: str, keyword: str) -> bool:
    """Match a keyword without treating `不可使用` as `可使用`."""
    keyword = keyword.lower()
    start = 0
    while True:
        index = text.find(keyword, start)
        if index < 0:
            return False
        if index == 0 or text[index - 1] not in NEGATION_PREFIXES or keyword[0] in NEGATION_PREFIXES:
            return True
        start = index + len(keyword)


def evaluate_coverage_v2(
    ai_output: str, coverage_items: list[dict[str, Any]]
) -> MetricResult:
    cases = parse_ai_output(ai_output)
    if not coverage_items:
        return MetricResult(1.0, {"coverage_items": []})

    item_results: list[dict[str, Any]] = []
    for item in coverage_items:
        keywords = [str(keyword) for keyword in item.get("keywords", [])]
        required_case_type = item.get("required_case_type")
        keyword_case_ids: dict[str, set[str]] = {keyword: set() for keyword in keywords}

        for case in cases:
            if required_case_type and case.get("type") != required_case_type:
                continue
            case_id = str(case.get("id", "UNKNOWN"))
            texts = [_field_text(case, field) for field in COVERAGE_FIELDS]
            for keyword in keywords:
                if any(_contains_keyword(text, keyword) for text in texts):
                    keyword_case_ids[keyword].add(case_id)

        matched_keywords = [keyword for keyword in keywords if keyword_case_ids[keyword]]
        matched_case_ids = sorted(
            {case_id for ids in keyword_case_ids.values() for case_id in ids}
        )
        match_type = item.get("match_type", "any")
        if match_type == "all":
            covered = bool(keywords) and len(matched_keywords) == len(keywords)
        elif match_type == "any":
            covered = bool(matched_keywords)
        else:
            raise ValueError(f"Unsupported coverage match_type: {match_type}")

        item_results.append(
            {
                "id": item["id"],
                "description": item["description"],
                "match_type": match_type,
                "required_case_type": required_case_type,
                "severity": item["severity"],
                "covered": covered,
                "matched_case_ids": matched_case_ids,
                "matched_keywords": matched_keywords,
            }
        )

    covered_count = sum(item["covered"] for item in item_results)
    return MetricResult(
        round(covered_count / len(item_results), 4),
        {
            "covered_items": covered_count,
            "total_items": len(item_results),
            "coverage_items": item_results,
        },
    )
