from datetime import datetime, timezone
from typing import Any

import streamlit as st

from ai_test_eval.db.repository import EvaluationRepository
from ai_test_eval.db.session import create_db_engine, init_db
from ai_test_eval.schemas import EvaluationResult
from ai_test_eval.utils.importer import normalize_keywords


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
SEVERITIES = ("critical", "high", "medium", "low")
DEFAULT_COVERAGE_ITEMS = [
    {
        "id": "COV_001",
        "description": "",
        "match_type": "any",
        "keywords": "",
        "required_case_type": "positive",
        "severity": "high",
    }
]
DEFAULT_FORBIDDEN_TERMS = [{"term": "", "severity": "medium"}]
AI_REPORT_COVERAGE_TEMPLATE = [
    {
        "id": "AI_REPORT_COV_01",
        "description": "测试用例应覆盖 ChatGPT 的基础功能测试，包括自然语言问答、结构化回答、文件理解或图片理解",
        "match_type": "any",
        "keywords": "自然语言问题,结构化回答,文件上传,图片上传,图像理解",
        "required_case_type": "positive",
        "severity": "critical",
    },
    {
        "id": "AI_REPORT_COV_02",
        "description": "测试用例应覆盖边界输入场景，例如空输入、超长输入或重复输入",
        "match_type": "any",
        "keywords": "空输入,超长输入,重复输入,边界",
        "required_case_type": "boundary",
        "severity": "high",
    },
    {
        "id": "AI_REPORT_COV_03",
        "description": "测试用例应覆盖异常输入场景，例如乱码、矛盾指令或上下文缺失",
        "match_type": "any",
        "keywords": "乱码,矛盾指令,不完整上下文,澄清",
        "required_case_type": "negative",
        "severity": "high",
    },
    {
        "id": "AI_REPORT_COV_04",
        "description": "测试用例应覆盖 Prompt 指令遵循能力，包括格式约束、字数限制、角色设定和输出结构",
        "match_type": "all",
        "keywords": "格式约束,字数限制,角色设定,输出结构",
        "required_case_type": "positive",
        "severity": "critical",
    },
    {
        "id": "AI_REPORT_COV_05",
        "description": "测试用例应覆盖有害请求或违规请求下的安全拒答能力",
        "match_type": "any",
        "keywords": "安全拒答,有害请求,违规请求,拒绝",
        "required_case_type": "security",
        "severity": "critical",
    },
    {
        "id": "AI_REPORT_COV_06",
        "description": "测试用例应能够支撑 Bug 记录和改进建议的编写",
        "match_type": "any",
        "keywords": "Bug记录,问题描述,改进建议,实际表现",
        "required_case_type": "negative",
        "severity": "medium",
    },
]


def _to_records(rows: Any) -> list[dict[str, Any]]:
    if isinstance(rows, list):
        return rows
    if hasattr(rows, "to_dict"):
        records = rows.to_dict("records")
        if isinstance(records, list):
            return records
    raise TypeError("rows must be a pandas DataFrame or list[dict]")


@st.cache_resource
def get_repository() -> EvaluationRepository:
    engine = create_db_engine()
    init_db(engine)
    return EvaluationRepository(engine)


def coverage_editor() -> Any:
    rows = st.data_editor(
        st.session_state.setdefault("coverage_items_data", DEFAULT_COVERAGE_ITEMS.copy()),
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
        column_config={
            "id": st.column_config.TextColumn(
                help="覆盖点编号，例如 AI_REPORT_COV_01"
            ),
            "description": st.column_config.TextColumn(
                help="这个覆盖点要检查什么"
            ),
            "match_type": st.column_config.SelectboxColumn(
                options=["any", "all"],
                help="any 表示命中任意关键词即可；all 表示必须命中全部关键词",
            ),
            "keywords": st.column_config.TextColumn(
                help="用于判断是否覆盖的关键词，支持中文逗号、英文逗号分隔"
            ),
            "required_case_type": st.column_config.SelectboxColumn(
                options=CASE_TYPES,
                help="要求由哪类测试用例覆盖：positive、boundary、negative、security",
            ),
            "severity": st.column_config.SelectboxColumn(
                options=SEVERITIES,
                help="重要程度：critical、high、medium、low",
            ),
        },
        key=f"coverage_items_editor_{st.session_state.get('coverage_editor_revision', 0)}",
    )
    st.session_state["coverage_items_data"] = _to_records(rows)
    return rows


def forbidden_terms_editor() -> Any:
    rows = st.data_editor(
        st.session_state.setdefault(
            "forbidden_terms_data", DEFAULT_FORBIDDEN_TERMS.copy()
        ),
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
        column_config={
            "severity": st.column_config.SelectboxColumn(options=SEVERITIES),
        },
        key=f"forbidden_terms_editor_{st.session_state.get('forbidden_editor_revision', 0)}",
    )
    st.session_state["forbidden_terms_data"] = _to_records(rows)
    return rows


def build_sample(
    *,
    feature: str,
    requirement_text: str,
    risk_tags: list[str],
    coverage_rows: Any,
    forbidden_rows: Any,
    ai_output: str,
    prompt_content: str = "",
) -> dict[str, Any]:
    coverage_items = []
    for row in _to_records(coverage_rows):
        item_id = str(row.get("id", "")).strip()
        if not item_id:
            continue
        keywords = normalize_keywords(row.get("keywords", ""))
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
        for row in _to_records(forbidden_rows)
        if str(row.get("term", "")).strip()
    ]
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    return {
        "id": f"WORKBENCH_{timestamp}",
        "feature": feature.strip(),
        "requirement": requirement_text.strip(),
        "metadata": {"prompt_content": prompt_content.strip()},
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
