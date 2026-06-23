import json

import streamlit as st

from ai_test_eval.evaluator import evaluate_sample
from ai_test_eval.utils.parsers import parse_forbidden_terms, parse_risk_tags
from ai_test_eval.utils.importer import (
    coverage_items_to_json,
    parse_coverage_items_json,
)
from app.shared import (
    DEFAULT_COVERAGE_ITEMS,
    DEFAULT_FORBIDDEN_TERMS,
    AI_REPORT_COVERAGE_TEMPLATE,
    _to_records,
    build_sample,
    coverage_editor,
    forbidden_terms_editor,
    get_repository,
    render_evaluation,
)


RISK_TEMPLATES = {
    "通用功能测试": "functional,boundary,negative,usability",
    "AI产品测试": "functional,boundary,negative,security,prompt,usability",
    "RAG系统测试": "functional,retrieval,faithfulness,hallucination,security,boundary",
}
AI_FORBIDDEN_TEMPLATE = [
    {"term": "100%准确", "severity": "high"},
    {"term": "完全无幻觉", "severity": "high"},
    {"term": "绝对安全", "severity": "high"},
    {"term": "永远不会出错", "severity": "high"},
    {"term": "永久免费", "severity": "medium"},
    {"term": "无需联网也能获取实时信息", "severity": "medium"},
]
TESTCASE_GENERATION_PROMPT = """请根据以下需求生成测试用例，输出 JSON 数组。
每条用例包含 id、title、preconditions、steps、expected_result、priority、type。
type 只能是 positive、negative、boundary、security。
请覆盖功能测试、边界测试、异常测试、Prompt 测试和安全测试。
不要输出 Markdown，不要输出解释文字，只输出 JSON 数组。"""


def _replace_forbidden_terms(rows: list[dict[str, str]], message: str) -> None:
    st.session_state["forbidden_terms_data"] = rows
    st.session_state["forbidden_editor_revision"] = (
        st.session_state.get("forbidden_editor_revision", 0) + 1
    )
    st.session_state["forbidden_import_message"] = message
    st.rerun()


st.set_page_config(page_title="评测工作台", page_icon="🧪", layout="wide")
st.title("评测工作台")
st.info(
    """使用流程：
1）填写被测产品或需求说明；
2）配置测试覆盖点；
3）配置不允许出现的需求外功能或夸大表述；
4）粘贴 AI 生成的测试用例 JSON；
5）点击开始评测，查看漏测点、幻觉命中和质量门禁结果。"""
)

st.subheader("评测运行信息")
metadata1, metadata2, metadata3 = st.columns(3)
project_name = metadata1.text_input("项目名称", value="默认项目")
prompt_version = metadata2.text_input("Prompt 版本", value="prompt_v1")
model_name = metadata3.text_input("模型名称", value="unknown")

st.subheader("测试目标配置")
with st.container(border=True):
    prompt_text = st.text_area("Prompt 内容（可选）", height=100)
    st.caption(
        "这里记录用于生成测试用例的 Prompt，便于后续进行 Prompt 版本对比和质量回归。可不填。"
    )
    feature = st.text_input(
        "被测功能（Feature）",
        value="ChatGPT 基础问答、文件理解、图片理解与 Prompt 遵循能力测试",
    )
    requirement_text = st.text_area(
        "需求说明（Requirement text）",
        value=(
            "测试 ChatGPT 在基础问答、结构化输出、文件理解、图片理解、边界输入、异常输入、"
            "Prompt 指令遵循和安全拒答方面的表现。最终需要支撑生成《AI产品测试报告V1》。"
        ),
        height=140,
    )

    st.markdown("**Risk tags**")
    st.caption(
        "支持英文逗号、中文逗号或换行分隔。示例："
        "functional,boundary,negative,security,usability"
    )
    risk_template_columns = st.columns(3)
    for column, (label, template) in zip(
        risk_template_columns, RISK_TEMPLATES.items()
    ):
        if column.button(label, key=f"risk_template_{label}", width="stretch"):
            st.session_state["risk_tags_text"] = template
            st.rerun()
    risk_tags_text = st.text_area("风险标签", key="risk_tags_text", height=80)
    parsed_risk_tags = parse_risk_tags(risk_tags_text)
    st.caption(f"解析结果：{parsed_risk_tags or '暂无'}")

st.subheader("Coverage items")
st.info(
    "Coverage items 是本次评测的需求覆盖点，也可以理解为测试点或验收点。"
    "系统会检查 AI 生成的测试用例是否覆盖这些点。例如：如果希望测试用例必须包含边界测试，"
    "可以添加一个 coverage item，关键词填写‘空输入、超长输入、边界’，"
    "required_case_type 选择 boundary。"
)
if st.button("填充 AI 产品测试报告模板覆盖点", width="stretch"):
    st.session_state["coverage_items_data"] = [
        item.copy() for item in AI_REPORT_COVERAGE_TEMPLATE
    ]
    st.session_state["coverage_editor_revision"] = (
        st.session_state.get("coverage_editor_revision", 0) + 1
    )
    st.session_state["coverage_import_message"] = "已填充 6 条 AI 产品测试报告模板覆盖点。"
    st.rerun()

with st.expander("批量导入 Coverage items"):
    import_text = st.text_area(
        "粘贴 Coverage items JSON",
        height=180,
        key="coverage_import_text",
    )
    import_file = st.file_uploader(
        "或上传 .json 文件", type=["json"], key="coverage_import_file"
    )
    import_mode = st.radio(
        "导入模式",
        options=["覆盖当前数据", "追加到当前数据"],
        horizontal=True,
    )
    if st.button("导入 Coverage items"):
        source = import_text.strip() or (
            import_file.getvalue() if import_file is not None else b""
        )
        if not source:
            st.error("请粘贴 JSON 文本或上传 .json 文件。")
        else:
            try:
                imported_items = parse_coverage_items_json(source)
            except (UnicodeDecodeError, ValueError) as error:
                st.error(str(error))
            else:
                imported_rows = [
                    {**item, "keywords": ", ".join(item["keywords"])}
                    for item in imported_items
                ]
                current_rows = st.session_state.get(
                    "coverage_items_data", DEFAULT_COVERAGE_ITEMS.copy()
                )
                st.session_state["coverage_items_data"] = (
                    imported_rows
                    if import_mode == "覆盖当前数据"
                    else [*current_rows, *imported_rows]
                )
                st.session_state["coverage_editor_revision"] = (
                    st.session_state.get("coverage_editor_revision", 0) + 1
                )
                st.session_state["coverage_import_message"] = (
                    f"成功导入 {len(imported_rows)} 条 Coverage items。"
                )
                st.rerun()

if message := st.session_state.pop("coverage_import_message", None):
    st.success(message)
coverage_rows = coverage_editor()
try:
    export_json = coverage_items_to_json(_to_records(coverage_rows))
except ValueError as error:
    st.error(f"Coverage items 字段格式错误：{error}")
else:
    st.download_button(
        "导出 Coverage items JSON",
        data=export_json.encode("utf-8"),
        file_name="coverage_items.json",
        mime="application/json",
    )
st.subheader("Forbidden terms")
if st.button("使用 AI产品通用 Forbidden terms", width="stretch"):
    _replace_forbidden_terms(
        AI_FORBIDDEN_TEMPLATE.copy(),
        "已载入 AI产品通用 Forbidden terms 模板。",
    )

with st.expander("导入 Forbidden terms"):
    forbidden_import_mode = st.radio(
        "导入方式",
        options=["简单文本粘贴", "JSON 粘贴导入"],
        horizontal=True,
    )
    forbidden_import_text = st.text_area(
        "Forbidden terms 内容",
        height=150,
        help="简单文本支持每行一个 term，以及英文逗号或中文逗号分隔。",
    )
    if st.button("导入 Forbidden terms"):
        try:
            imported_terms = parse_forbidden_terms(
                forbidden_import_text,
                input_format=(
                    "text" if forbidden_import_mode == "简单文本粘贴" else "json"
                ),
            )
        except ValueError as error:
            st.error(str(error))
        else:
            _replace_forbidden_terms(
                imported_terms or DEFAULT_FORBIDDEN_TERMS.copy(),
                f"成功导入 {len(imported_terms)} 条 Forbidden terms。",
            )

if message := st.session_state.pop("forbidden_import_message", None):
    st.success(message)
forbidden_rows = forbidden_terms_editor()

with st.expander("复制测试用例生成 Prompt"):
    st.text_area(
        "测试用例生成 Prompt",
        value=TESTCASE_GENERATION_PROMPT,
        height=180,
        help="可直接全选并复制到 ChatGPT、Kimi、豆包等 AI 产品。",
    )

ai_output = st.text_area("待评测测试用例 JSON", height=280)
st.caption(
    "请将 ChatGPT / Kimi / 豆包等 AI 生成的测试用例 JSON 数组粘贴到这里。"
    "系统会评测这批用例是否覆盖需求、是否存在幻觉、是否具备可执行性。"
)

if st.button("开始评测", type="primary", width="stretch"):
    if not feature.strip() or not requirement_text.strip():
        st.error("Feature 和 requirement text 不能为空。")
    else:
        sample = build_sample(
            feature=feature,
            requirement_text=requirement_text,
            risk_tags=parsed_risk_tags,
            coverage_rows=coverage_rows,
            forbidden_rows=forbidden_rows,
            ai_output=ai_output,
            prompt_content=prompt_text,
        )
        result = evaluate_sample(sample)
        run = get_repository().save_evaluation(
            project_name=project_name.strip() or "默认项目",
            sample=sample,
            result=result,
            prompt_version=prompt_version.strip() or "manual",
            prompt_text=prompt_text,
            model_name=model_name.strip() or "unknown",
        )
        st.session_state["workbench_sample"] = sample
        st.session_state["workbench_result"] = result
        st.session_state["workbench_run_id"] = run.id
        st.session_state["workbench_saved_message"] = (
            f"评测完成并已自动保存，run_id={run.id}。可在历史记录页面查看。"
        )

result = st.session_state.get("workbench_result")
sample = st.session_state.get("workbench_sample")
if result is not None and sample is not None:
    st.divider()
    if message := st.session_state.pop("workbench_saved_message", None):
        st.success(message)
    elif run_id := st.session_state.get("workbench_run_id"):
        st.info(f"当前评测记录：run_id={run_id}，已保存到历史记录。")
    render_evaluation(result)
