import streamlit as st

from ai_test_eval.evaluator import FAILURE_TYPES
from app.shared import get_repository


st.set_page_config(page_title="历史记录", page_icon="🕘", layout="wide")
st.title("历史记录")
repository = get_repository()
projects = repository.list_projects()
project_by_name = {project.name: project.id for project in projects}

filter1, filter2, filter3 = st.columns(3)
project_name = filter1.selectbox("Project", ["全部", *project_by_name])
passed_label = filter2.selectbox("Passed", ["全部", "通过", "失败"])
failure_type = filter3.selectbox("Failure type", ["全部", *FAILURE_TYPES])

passed_filter = {"全部": None, "通过": True, "失败": False}[passed_label]
rows = repository.list_evaluation_runs(
    project_id=project_by_name.get(project_name),
    passed=passed_filter,
    failure_type=None if failure_type == "全部" else failure_type,
)
st.caption(f"当前筛选条件下共 {len(rows)} 条已保存评测记录。")

if not rows:
    st.info("暂无符合条件的评测记录。")
else:
    display_rows = [
        {
            "run_id": row["id"],
            "时间": row["created_at"],
            "project": row["project"],
            "feature": row["feature"],
            "prompt_version": row["prompt_version"],
            "model_name": row["model_name"],
            "passed": row["passed"],
            "failure_types": ", ".join(row["failure_types"]),
            "overall_score": row["overall_score"],
        }
        for row in rows
    ]
    event = st.dataframe(
        display_rows,
        width="stretch",
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
    )
    if event.selection.rows:
        selected = rows[event.selection.rows[0]]
        st.subheader(f"Run #{selected['id']} 完整详情")
        st.json(selected["details"])
