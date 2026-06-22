import streamlit as st

from app.shared import get_repository


st.set_page_config(page_title="数据集管理", page_icon="📦", layout="wide")
st.title("数据集管理")
repository = get_repository()

st.subheader("导出 JSONL")
projects = repository.list_projects()
project_by_name = {project.name: project.id for project in projects}
selected_project = st.selectbox("导出项目", ["全部项目", *project_by_name])
exported = repository.export_samples(project_by_name.get(selected_project))
jsonl_text = repository.to_jsonl(exported)
st.download_button(
    "下载 JSONL",
    data=jsonl_text.encode("utf-8"),
    file_name="ai_testcase_dataset_v02.jsonl",
    mime="application/x-ndjson",
    disabled=not exported,
)
st.caption(f"当前可导出 {len(exported)} 条记录。")

st.divider()
st.subheader("导入 v0.2 JSONL")
import_project = st.text_input("导入到项目", value="JSONL Import")
uploaded_file = st.file_uploader("选择 JSONL 文件", type=["jsonl"])
if st.button("导入数据库", type="primary", disabled=uploaded_file is None):
    try:
        text = uploaded_file.getvalue().decode("utf-8-sig")
        samples = repository.parse_jsonl_text(text)
        runs = repository.import_samples(
            samples, project_name=import_project.strip() or "JSONL Import"
        )
    except (UnicodeDecodeError, ValueError, KeyError) as error:
        st.error(str(error))
    else:
        st.success(f"已导入并评测 {len(runs)} 条记录。")
