import json
import re
from typing import Literal


def _deduplicate(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))


def parse_risk_tags(text: str) -> list[str]:
    values = [value.strip() for value in re.split(r"[,，\r\n]+", text)]
    return _deduplicate(values)


def parse_forbidden_terms(
    text: str, input_format: Literal["auto", "text", "json"] = "auto"
) -> list[dict[str, str]]:
    stripped = text.strip()
    if not stripped:
        return []

    use_json = input_format == "json" or (
        input_format == "auto" and stripped.startswith("[")
    )
    if not use_json:
        terms = [term.strip() for term in re.split(r"[,，\r\n]+", stripped)]
        return [{"term": term, "severity": "medium"} for term in _deduplicate(terms)]

    try:
        payload = json.loads(stripped)
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid forbidden terms JSON: {error}") from error
    if not isinstance(payload, list):
        raise ValueError("Forbidden terms JSON must be an array")

    results: list[dict[str, str]] = []
    seen: set[str] = set()
    for index, item in enumerate(payload, start=1):
        if isinstance(item, str):
            term = item.strip()
            severity = "medium"
        elif isinstance(item, dict):
            term = item.get("term")
            severity = item.get("severity", "medium")
            if not isinstance(term, str) or not term.strip():
                raise ValueError(
                    f"forbidden_terms[{index}].term must be a non-empty string"
                )
            if not isinstance(severity, str) or not severity.strip():
                raise ValueError(
                    f"forbidden_terms[{index}].severity must be a non-empty string"
                )
            term = term.strip()
            severity = severity.strip()
        else:
            raise ValueError(f"forbidden_terms[{index}] must be a string or object")

        if term and term not in seen:
            results.append({"term": term, "severity": severity})
            seen.add(term)
    return results
