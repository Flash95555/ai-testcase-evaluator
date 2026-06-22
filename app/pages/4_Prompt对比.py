import streamlit as st

from app.shared import get_repository


st.set_page_config(page_title="Prompt 对比", page_icon="⚖️", layout="wide")
st.title("Prompt 对比")
repository = get_repository()
requirements = repository.list_requirements()

if not requirements:
    st.info("暂无需求数据，请先在评测工作台保存结果。")
else:
    labels = {
        f"#{requirement.id} · {requirement.feature} · {requirement.sample_id}": requirement.id
        for requirement in requirements
    }
    selected_label = st.selectbox("Requirement", labels)
    rows = repository.prompt_comparison(labels[selected_label])
    comparison = [
        {
            "prompt_version": row["prompt_version"],
            "model_name": row["model_name"],
            "overall_score": row["overall_score"],
            "coverage_score": row["coverage_score"],
            "hallucination_score": row["hallucination_score"],
            "passed": row["passed"],
        }
        for row in rows
    ]
    st.dataframe(comparison, width="stretch", hide_index=True)
