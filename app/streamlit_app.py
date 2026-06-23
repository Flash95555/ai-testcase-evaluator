import streamlit as st

from app.shared import get_repository


st.set_page_config(page_title="AI 测试工作台", page_icon="🧪", layout="wide")
repository = get_repository()

st.title("AI 生成测试用例质量评测系统")
st.caption("v0.3 · Streamlit AI 测试工作台")
st.write(
    "从左侧页面进入评测工作台、历史记录、数据集管理、Prompt 对比或 AI 产品测试报告生成器。"
    "所有保存结果都写入本地 SQLite 数据库。"
)

projects = repository.list_projects()
runs = repository.list_evaluation_runs()
column1, column2, column3 = st.columns(3)
column1.metric("项目数", len(projects))
column2.metric("评测次数", len(runs))
column3.metric("通过次数", sum(row["passed"] for row in runs))
