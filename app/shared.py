from datetime import datetime, timezone
from typing import Any

import streamlit as st

from ai_test_eval.db.repository import EvaluationRepository
from ai_test_eval.db.session import create_db_engine, init_db
from ai_test_eval.schemas import EvaluationResult


RISK_TAGS = (
    "functional",
    "security",
    "boundary",
    "negative",
    "compatibility",
    "business",
    "usability",
)
CASE_TYPES = ("positive", "negative", "boundary", "security")
SEVERITIES = ("low", "medium", "high", "critical")


@st.cache_resource
def get_repository() -> EvaluationRepository:
    engine = create_db_engine()
    init_db(engine)
    return EvaluationRepository(engine)


def coverage_editor() -> Any:
    return st.data_editor(
        [
            {
                "id": "COV_001",
                "description": "",
                "match_type": "any",
                "keywords": "",
                "required_case_type": "positive",
                "severity": "high",
            }
        ],
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
        column_config={
            "match_type": st.column_config.SelectboxColumn(options=["any", "all"]),
            "required_case_type": st.column_config.SelectboxColumn(options=CASE_TYPES),
            "severity": st.column_config.SelectboxColumn(options=SEVERITIES),
            "keywords": st.column_config.TextColumn(help="多个关键词用逗号分隔"),
        },
        key="coverage_items_editor",
    )


def forbidden_terms_editor() -> Any:
    return st.data_editor(
        [{"term": "", "severity": "high"}],
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
        column_config={
            "severity": st.column_config.SelectboxColumn(options=SEVERITIES),
        },
        key="forbidden_terms_editor",
    )


def build_sample(
    *,
    feature: str,
    requirement_text: str,
    risk_tags: list[str],
    coverage_rows: Any,
    forbidden_rows: Any,
    ai_output: str,
) -> dict[str, Any]:
    coverage_items = []
    for row in coverage_rows.to_dict("records"):
        item_id = str(row.get("id", "")).strip()
        if not item_id:
            continue
        keywords = [
            keyword.strip()
            for keyword in str(row.get("keywords", "")).replace("，", ",").split(",")
            if keyword.strip()
        ]
        coverage_items.append(
            {
                "id": item_id,
                "description": str(row.get("description", "")).strip(),
                "match_type": str(row.get("match_type", "any")),
                "keywords": keywords,
                "required_case_type": str(row.get("required_case_type", "")) or None,
                "severity": str(row.get("severity", "medium")),
            }
        )

    forbidden_terms = [
        {
            "term": str(row.get("term", "")).strip(),
            "severity": str(row.get("severity", "medium")),
        }
        for row in forbidden_rows.to_dict("records")
        if str(row.get("term", "")).strip()
    ]
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    return {
        "id": f"WORKBENCH_{timestamp}",
        "feature": feature.strip(),
        "requirement": requirement_text.strip(),
        "risk_tags": risk_tags,
        "golden": {
            "coverage_items": coverage_items,
            "forbidden_terms": forbidden_terms,
            "min_case_count": 1,
            "quality_threshold": 0.7,
            "min_coverage": 0.8,
            "min_executability": 0.8,
            "min_risk_coverage": 0.8,
        },
        "ai_output": ai_output.strip(),
    }


def render_evaluation(result: EvaluationResult) -> None:
    if result.passed:
        st.success("评测通过")
    else:
        st.error("评测未通过")

    st.write("失败类型：", result.failure_types or "无")
    columns = st.columns(6)
    columns[0].metric("综合分", f"{result.overall_score:.4f}")
    for column, (name, score) in zip(columns[1:], result.metric_scores.items()):
        column.metric(name, f"{score:.4f}")

    st.subheader("质量门禁")
    st.json(result.quality_gate)

    st.subheader("需求覆盖明细")
    coverage_items = result.details.get("coverage", {}).get("coverage_items", [])
    st.dataframe(coverage_items, width="stretch", hide_index=True)

    st.subheader("幻觉命中明细")
    findings = result.details.get("hallucination", {}).get("findings", [])
    if findings:
        st.dataframe(findings, width="stretch", hide_index=True)
    else:
        st.info("未发现需求外功能。")

    with st.expander("完整 details"):
        st.json(result.details)
