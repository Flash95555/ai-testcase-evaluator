import streamlit as st

from ai_test_eval.evaluator import evaluate_sample
from app.shared import (
    RISK_TAGS,
    build_sample,
    coverage_editor,
    forbidden_terms_editor,
    get_repository,
    render_evaluation,
)


st.set_page_config(page_title="评测工作台", page_icon="🧪", layout="wide")
st.title("评测工作台")

metadata1, metadata2, metadata3 = st.columns(3)
project_name = metadata1.text_input("项目名称", value="默认项目")
prompt_version = metadata2.text_input("Prompt 版本", value="prompt_v1")
model_name = metadata3.text_input("模型名称", value="unknown")
prompt_text = st.text_area("Prompt 内容（可选）", height=100)

feature = st.text_input("Feature")
requirement_text = st.text_area("Requirement text", height=140)
risk_tags = st.multiselect("Risk tags", options=RISK_TAGS)

st.subheader("Coverage items")
coverage_rows = coverage_editor()
st.subheader("Forbidden terms")
forbidden_rows = forbidden_terms_editor()
ai_output = st.text_area("AI output（JSON 数组字符串）", height=280)

if st.button("开始评测", type="primary", width="stretch"):
    if not feature.strip() or not requirement_text.strip():
        st.error("Feature 和 requirement text 不能为空。")
    else:
        sample = build_sample(
            feature=feature,
            requirement_text=requirement_text,
            risk_tags=risk_tags,
            coverage_rows=coverage_rows,
            forbidden_rows=forbidden_rows,
            ai_output=ai_output,
        )
        result = evaluate_sample(sample)
        st.session_state["workbench_sample"] = sample
        st.session_state["workbench_result"] = result

result = st.session_state.get("workbench_result")
sample = st.session_state.get("workbench_sample")
if result is not None and sample is not None:
    st.divider()
    render_evaluation(result)
    if st.button("保存评测结果", width="stretch"):
        run = get_repository().save_evaluation(
            project_name=project_name.strip() or "默认项目",
            sample=sample,
            result=result,
            prompt_version=prompt_version.strip() or "manual",
            prompt_text=prompt_text,
            model_name=model_name.strip() or "unknown",
        )
        st.success(f"评测结果已保存，run_id={run.id}")
