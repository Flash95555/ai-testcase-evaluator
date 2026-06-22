import json
from pathlib import Path

import pytest

from ai_test_eval.evaluator import evaluate_sample
from ai_test_eval.loader import load_jsonl, load_weights
from ai_test_eval.metrics.coverage import evaluate_coverage_v2
from ai_test_eval.metrics.hallucination import evaluate_hallucination


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data/eval_cases/testcase_generation_v1.jsonl"
WEIGHTS_PATH = PROJECT_ROOT / "configs/metric_weights.yaml"
SAMPLES = load_jsonl(DATASET_PATH)
WEIGHTS = load_weights(WEIGHTS_PATH)


def _ai_output(*cases: dict) -> str:
    return json.dumps(cases, ensure_ascii=False)


def _coverage_item(
    *, match_type: str, keywords: list[str], required_case_type: str = "negative"
) -> dict:
    return {
        "id": "COV_TEST",
        "description": "反例覆盖点",
        "match_type": match_type,
        "keywords": keywords,
        "required_case_type": required_case_type,
        "severity": "high",
    }


def _case(**overrides: object) -> dict:
    case = {
        "id": "TC_001",
        "title": "普通标题",
        "preconditions": "用户已登录",
        "steps": ["输入测试数据", "点击提交"],
        "expected_result": "系统拒绝本次操作",
        "priority": "P1",
        "type": "negative",
    }
    case.update(overrides)
    return case


@pytest.mark.parametrize("sample", SAMPLES, ids=lambda sample: sample["id"])
def test_expected_quality_outcome(sample: dict) -> None:
    result = evaluate_sample(sample, WEIGHTS)
    expected = sample["expected_result"]

    assert result.passed is expected["should_pass"]
    assert set(result.failure_types) == set(expected["expected_failure_types"])


def test_negative_phrase_does_not_match_positive_keyword() -> None:
    item = _coverage_item(match_type="any", keywords=["可使用"])
    output = _ai_output(_case(expected_result="该优惠券不可使用"))

    result = evaluate_coverage_v2(output, [item])

    assert result.score == 0.0
    assert result.details["coverage_items"][0]["matched_keywords"] == []


def test_keywords_only_in_title_do_not_count_as_coverage() -> None:
    item = _coverage_item(match_type="all", keywords=["链接过期", "不可使用"])
    output = _ai_output(_case(title="链接过期且不可使用"))

    result = evaluate_coverage_v2(output, [item])

    assert result.score == 0.0
    assert result.details["coverage_items"][0]["matched_case_ids"] == []


def test_all_match_requires_every_keyword() -> None:
    item = _coverage_item(match_type="all", keywords=["连续5次", "锁定30分钟"])
    output = _ai_output(_case(expected_result="连续5次密码错误后账号被锁定"))

    result = evaluate_coverage_v2(output, [item])

    details = result.details["coverage_items"][0]
    assert details["covered"] is False
    assert details["matched_keywords"] == ["连续5次"]
    assert details["matched_case_ids"] == ["TC_001"]


def test_invalid_json_has_invalid_ai_output_failure() -> None:
    sample = {
        "id": "INVALID_JSON",
        "risk_tags": [],
        "golden": {
            "coverage_items": [],
            "forbidden_terms": [],
            "min_case_count": 1,
            "quality_threshold": 0.7,
        },
        "ai_output": "not-json",
    }

    result = evaluate_sample(sample, WEIGHTS)

    assert "invalid_ai_output" in result.failure_types
    assert result.quality_gate["checks"]["valid_ai_output"] is False


def test_hallucination_finding_contains_case_and_field() -> None:
    output = _ai_output(_case(steps=["点击语音搜索", "说出商品名称"]))

    result = evaluate_hallucination(
        output, [{"term": "语音搜索", "severity": "critical"}]
    )

    assert result.details["findings"] == [
        {
            "term": "语音搜索",
            "case_id": "TC_001",
            "field": "steps",
            "severity": "critical",
        }
    ]


def test_coverage_result_traces_matching_cases_and_keywords() -> None:
    item = _coverage_item(
        match_type="any", keywords=["密码为空", "密码不能为空"]
    )
    output = _ai_output(_case(expected_result="提示密码不能为空"))

    result = evaluate_coverage_v2(output, [item])

    assert result.details["coverage_items"][0] == {
        "id": "COV_TEST",
        "description": "反例覆盖点",
        "match_type": "any",
        "required_case_type": "negative",
        "severity": "high",
        "covered": True,
        "matched_case_ids": ["TC_001"],
        "matched_keywords": ["密码不能为空"],
    }


def test_dataset_uses_v02_schema() -> None:
    assert len(SAMPLES) == 5
    for sample in SAMPLES:
        assert "expected_result" in sample
        assert "coverage_items" in sample["golden"]
        assert "must_cover" not in sample["golden"]
