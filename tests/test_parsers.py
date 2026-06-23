import json

import pytest

from ai_test_eval.utils.parsers import parse_forbidden_terms, parse_risk_tags


def test_parse_risk_tags_supports_commas_newlines_and_deduplication() -> None:
    text = "functional,boundary，negative\nsecurity\r\nusability,functional"

    assert parse_risk_tags(text) == [
        "functional",
        "boundary",
        "negative",
        "security",
        "usability",
    ]


def test_parse_forbidden_terms_plain_text_defaults_to_medium() -> None:
    text = "100%准确,完全无幻觉，绝对安全\n永远不会出错"

    assert parse_forbidden_terms(text, input_format="text") == [
        {"term": "100%准确", "severity": "medium"},
        {"term": "完全无幻觉", "severity": "medium"},
        {"term": "绝对安全", "severity": "medium"},
        {"term": "永远不会出错", "severity": "medium"},
    ]


def test_parse_forbidden_terms_json_preserves_severity() -> None:
    text = json.dumps(
        [
            {"term": "100%准确", "severity": "high"},
            {"term": "完全无幻觉", "severity": "high"},
            "永久免费",
        ],
        ensure_ascii=False,
    )

    assert parse_forbidden_terms(text, input_format="json") == [
        {"term": "100%准确", "severity": "high"},
        {"term": "完全无幻觉", "severity": "high"},
        {"term": "永久免费", "severity": "medium"},
    ]


def test_parse_forbidden_terms_empty_text_returns_empty_list() -> None:
    assert parse_forbidden_terms("  \n") == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("not-json", "Invalid forbidden terms JSON"),
        ('{"term": "x"}', "must be an array"),
        ('[{"severity": "high"}]', "term must be"),
    ],
)
def test_parse_forbidden_terms_rejects_invalid_json(text: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_forbidden_terms(text, input_format="json")
