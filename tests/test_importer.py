import json

import pytest

from ai_test_eval.utils.importer import (
    coverage_items_to_json,
    parse_coverage_items_json,
)


def _item(keywords: object = None) -> dict:
    return {
        "id": "COV_001",
        "description": "登录成功",
        "match_type": "all",
        "keywords": ["正确账号", "进入首页"] if keywords is None else keywords,
        "required_case_type": "positive",
        "severity": "high",
    }


def test_parse_coverage_items_array_and_keyword_separators() -> None:
    text = json.dumps([_item("正确账号, 正确密码，进入首页、登录成功")])

    result = parse_coverage_items_json(text)

    assert result[0]["keywords"] == [
        "正确账号",
        "正确密码",
        "进入首页",
        "登录成功",
    ]


@pytest.mark.parametrize(
    "payload",
    [
        {"coverage_items": [_item()]},
        {"id": "LOGIN_001", "golden": {"coverage_items": [_item()]}},
    ],
)
def test_parse_coverage_items_from_complete_objects(payload: dict) -> None:
    result = parse_coverage_items_json(json.dumps(payload).encode("utf-8"))

    assert result == [_item()]


def test_export_coverage_items_normalizes_keywords_as_array() -> None:
    exported = coverage_items_to_json([_item("账号正确、密码正确")])

    assert json.loads(exported)[0]["keywords"] == ["账号正确", "密码正确"]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("not-json", "Invalid JSON"),
        (json.dumps({"other": []}), "contain coverage_items"),
        (json.dumps([{"id": "COV_001"}]), "missing fields"),
        (json.dumps([_item(123)]), "keywords must be"),
        (json.dumps([{**_item(), "match_type": "some"}]), "must be any or all"),
    ],
)
def test_invalid_import_reports_clear_error(text: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_coverage_items_json(text)
