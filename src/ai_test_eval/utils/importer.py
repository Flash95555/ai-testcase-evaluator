import json
import re
from typing import Any


REQUIRED_FIELDS = (
    "id",
    "description",
    "match_type",
    "keywords",
    "required_case_type",
    "severity",
)


def normalize_keywords(value: Any) -> list[str]:
    if isinstance(value, str):
        values = re.split(r"[,，、]", value)
    elif isinstance(value, list):
        values = value
    else:
        raise ValueError("keywords must be a string or an array")

    if not all(isinstance(keyword, str) for keyword in values):
        raise ValueError("keywords array must contain only strings")
    return [keyword.strip() for keyword in values if keyword.strip()]


def normalize_coverage_items(items: Any) -> list[dict[str, Any]]:
    if not isinstance(items, list):
        raise ValueError("coverage_items must be an array")

    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"coverage_items[{index}] must be an object")
        missing = [field for field in REQUIRED_FIELDS if field not in item]
        if missing:
            raise ValueError(
                f"coverage_items[{index}] missing fields: {', '.join(missing)}"
            )
        if not isinstance(item["id"], str) or not item["id"].strip():
            raise ValueError(f"coverage_items[{index}].id must be a non-empty string")
        if not isinstance(item["description"], str):
            raise ValueError(f"coverage_items[{index}].description must be a string")
        if item["match_type"] not in ("any", "all"):
            raise ValueError(f"coverage_items[{index}].match_type must be any or all")
        required_case_type = item["required_case_type"]
        if required_case_type is not None and not isinstance(required_case_type, str):
            raise ValueError(
                f"coverage_items[{index}].required_case_type must be a string or null"
            )
        if not isinstance(item["severity"], str) or not item["severity"].strip():
            raise ValueError(
                f"coverage_items[{index}].severity must be a non-empty string"
            )

        normalized.append(
            {
                "id": item["id"].strip(),
                "description": item["description"].strip(),
                "match_type": item["match_type"],
                "keywords": normalize_keywords(item["keywords"]),
                "required_case_type": (
                    required_case_type.strip() if required_case_type else None
                ),
                "severity": item["severity"].strip(),
            }
        )
    return normalized


def parse_coverage_items_json(text: str | bytes) -> list[dict[str, Any]]:
    if isinstance(text, bytes):
        text = text.decode("utf-8-sig")
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON: {error}") from error

    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict) and "coverage_items" in payload:
        items = payload["coverage_items"]
    elif (
        isinstance(payload, dict)
        and isinstance(payload.get("golden"), dict)
        and "coverage_items" in payload["golden"]
    ):
        items = payload["golden"]["coverage_items"]
    else:
        raise ValueError("JSON must be a coverage_items array or contain coverage_items")
    return normalize_coverage_items(items)


def coverage_items_to_json(items: Any) -> str:
    return json.dumps(
        normalize_coverage_items(items), ensure_ascii=False, indent=2
    )
