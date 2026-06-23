import pandas as pd

from app.shared import AI_REPORT_COVERAGE_TEMPLATE, _to_records, build_sample


def test_to_records_accepts_dataframe_and_list() -> None:
    records = [{"id": "COV_001", "keywords": "登录成功"}]

    assert _to_records(records) == records
    assert _to_records(pd.DataFrame(records)) == records


def test_build_sample_accepts_list_rows_and_keyword_formats() -> None:
    sample = build_sample(
        feature="用户登录",
        requirement_text="用户可以登录",
        risk_tags=["functional"],
        coverage_rows=[
            {
                "id": "COV_001",
                "description": "登录成功",
                "match_type": "all",
                "keywords": "正确账号,正确密码，进入首页",
                "required_case_type": "positive",
                "severity": "high",
            },
            {
                "id": "COV_002",
                "description": "账号锁定",
                "match_type": "all",
                "keywords": ["连续5次", "锁定30分钟"],
                "required_case_type": "security",
                "severity": "critical",
            },
        ],
        forbidden_rows=[{"term": "人脸识别", "severity": "high"}],
        ai_output="[]",
        prompt_content="请生成登录测试用例",
    )

    assert sample["golden"]["coverage_items"][0]["keywords"] == [
        "正确账号",
        "正确密码",
        "进入首页",
    ]
    assert sample["golden"]["coverage_items"][1]["keywords"] == [
        "连续5次",
        "锁定30分钟",
    ]
    assert sample["golden"]["forbidden_terms"] == [
        {"term": "人脸识别", "severity": "high"}
    ]
    assert sample["feature"] == "用户登录"
    assert sample["requirement"] == "用户可以登录"
    assert sample["metadata"] == {"prompt_content": "请生成登录测试用例"}


def test_ai_report_coverage_template_contains_six_complete_items() -> None:
    assert [item["id"] for item in AI_REPORT_COVERAGE_TEMPLATE] == [
        f"AI_REPORT_COV_{index:02d}" for index in range(1, 7)
    ]
    assert {item["required_case_type"] for item in AI_REPORT_COVERAGE_TEMPLATE} == {
        "positive",
        "boundary",
        "negative",
        "security",
    }
    assert AI_REPORT_COVERAGE_TEMPLATE[3]["match_type"] == "all"
