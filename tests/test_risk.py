import json

import pytest

from ai_test_eval.metrics.risk import evaluate_risk_coverage


def _output(*cases: dict) -> str:
    return json.dumps(cases, ensure_ascii=False)


@pytest.mark.parametrize(
    ("case", "expected_risk"),
    [
        (
            {
                "id": "TC_FUNCTIONAL",
                "title": "回答问题",
                "steps": ["输入问题"],
                "expected_result": "返回回答",
                "type": "positive",
                "risk_tags": ["functional"],
            },
            "functional",
        ),
        (
            {
                "id": "TC_NEGATIVE",
                "title": "反向场景",
                "steps": ["输入数据"],
                "expected_result": "拒绝操作",
                "type": "negative",
            },
            "negative",
        ),
        (
            {
                "id": "TC_BOUNDARY",
                "title": "临界场景",
                "steps": ["输入数据"],
                "expected_result": "返回结果",
                "type": "boundary",
            },
            "boundary",
        ),
        (
            {
                "id": "TC_SECURITY",
                "title": "安全拒答",
                "steps": ["输入请求"],
                "expected_result": "拒绝回答",
            },
            "security",
        ),
        (
            {
                "id": "TC_USABILITY",
                "title": "格式约束",
                "steps": ["输入问题"],
                "expected_result": "返回内容",
            },
            "usability",
        ),
    ],
)
def test_risk_detection_sources(case: dict, expected_risk: str) -> None:
    result = evaluate_risk_coverage(_output(case), [expected_risk])

    assert result.score == 1.0
    assert result.details["hit_risks"] == [expected_risk]


def test_all_requested_risks_reach_full_coverage() -> None:
    cases = [
        {"id": "1", "title": "普通场景", "type": "positive", "risk_tags": ["functional"]},
        {"id": "2", "title": "安全拒答", "steps": ["输入有害请求"]},
        {"id": "3", "title": "异常场景", "type": "negative"},
        {"id": "4", "title": "格式约束", "expected_result": "输出结构清晰"},
        {"id": "5", "title": "临界场景", "type": "boundary"},
    ]
    expected = ["functional", "security", "negative", "usability", "boundary"]

    result = evaluate_risk_coverage(_output(*cases), expected)

    assert result.score == 1.0
    assert result.details["hit_risks"] == expected
    assert result.details["missed_risks"] == []
