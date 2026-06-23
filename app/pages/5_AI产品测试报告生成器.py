from datetime import date

import streamlit as st

from ai_test_eval.reporting.report_service import (
    build_report_data,
    generate_report_outputs,
)
from ai_test_eval.utils.parsers import parse_risk_tags
from app.shared import _to_records, get_repository


PRODUCTS = ["ChatGPT", "Kimi", "豆包", "即梦AI", "自定义"]
TEST_SCOPES = [
    "功能测试",
    "边界测试",
    "异常测试",
    "Prompt测试",
    "Bug记录",
    "改进建议",
]
METRICS = ["structure", "coverage", "executability", "risk", "hallucination"]


st.set_page_config(page_title="AI产品测试报告生成器", page_icon="📄", layout="wide")
st.title("AI产品测试报告生成器")
st.code(
    """配置测试目标
  ↓
生成测试用例 Prompt
  ↓
粘贴 AI 生成测试用例
  ↓
评测用例质量
  ↓
人工执行测试
  ↓
记录执行结果和 Bug
  ↓
生成《AI产品测试报告V1》""",
    language=None,
)

repository = get_repository()

st.subheader("报告基本信息")
basic1, basic2, basic3 = st.columns(3)
report_title = basic1.text_input("报告标题", value="AI产品测试报告V1")
selected_product = basic2.selectbox("被测产品", PRODUCTS)
product_version = basic3.text_input("产品版本")
product_name = (
    st.text_input("自定义产品名称")
    if selected_product == "自定义"
    else selected_product
)
basic4, basic5, basic6 = st.columns(3)
tester = basic4.text_input("测试人员")
test_date = basic5.date_input("测试日期", value=date.today())
page_target = basic6.selectbox("页数目标", ["2页以内", "3页以内", "不限"])

test_scope = st.multiselect("测试范围", TEST_SCOPES, default=TEST_SCOPES)

st.subheader("关联评测结果")
runs = repository.list_evaluation_runs()
run_by_label = {
    f"Run #{run['id']} | {run['project']} | {run['feature']} | {run['overall_score']:.4f}": run
    for run in runs
}
run_options = ["手动填写", *run_by_label]
selected_run_label = st.selectbox("历史评测记录", run_options)
selected_run = run_by_label.get(selected_run_label)

if selected_run:
    evaluation_run_id = selected_run["id"]
    evaluation_summary = {
        "overall_score": selected_run["overall_score"],
        "passed": selected_run["passed"],
        "failure_types": selected_run["failure_types"],
        "metric_scores": selected_run["metric_scores"],
    }
    st.json(evaluation_summary)
else:
    if not runs:
        st.info("数据库暂无评测记录，请手动填写评测摘要。")
    evaluation_run_id = None
    manual1, manual2 = st.columns(2)
    manual_score = manual1.number_input(
        "Overall score", min_value=0.0, max_value=1.0, value=0.0, step=0.01
    )
    manual_passed = manual2.selectbox("Quality gate", ["未通过", "通过"])
    manual_failures = st.text_input(
        "Failure types", help="多个失败类型可用逗号、中文逗号或换行分隔。"
    )
    metric_rows = st.data_editor(
        [{"metric": metric, "score": 0.0} for metric in METRICS],
        width="stretch",
        hide_index=True,
        disabled=["metric"],
        column_config={
            "score": st.column_config.NumberColumn(min_value=0.0, max_value=1.0)
        },
        key="report_manual_metrics",
    )
    evaluation_summary = {
        "overall_score": manual_score,
        "passed": manual_passed == "通过",
        "failure_types": parse_risk_tags(manual_failures),
        "metric_scores": {
            str(row["metric"]): float(row["score"])
            for row in _to_records(metric_rows)
        },
    }

st.subheader("人工执行结果")
execution_rows = st.data_editor(
    [
        {
            "module": "",
            "test_item": "",
            "result": "未执行",
            "actual": "",
            "remark": "",
        }
    ],
    num_rows="dynamic",
    width="stretch",
    hide_index=True,
    column_config={
        "result": st.column_config.SelectboxColumn(
            options=["通过", "失败", "部分通过", "未执行"]
        )
    },
    key="report_execution_items",
)

st.subheader("Bug记录")
bug_rows = st.data_editor(
    [
        {
            "bug_id": "",
            "description": "",
            "severity": "Medium",
            "steps": "",
            "actual_result": "",
            "expected_result": "",
            "suggestion": "",
        }
    ],
    num_rows="dynamic",
    width="stretch",
    hide_index=True,
    column_config={
        "severity": st.column_config.SelectboxColumn(options=["High", "Medium", "Low"])
    },
    key="report_bug_items",
)

suggestions = st.text_area("改进建议", help="每行填写一条建议。", height=120)
conclusion = st.text_area(
    "测试结论",
    help="留空时系统会根据执行结果生成保守结论。",
    height=120,
)

if st.button("生成《AI产品测试报告V1》", type="primary", width="stretch"):
    if not product_name.strip():
        st.error("请填写被测产品名称。")
    else:
        report_data = build_report_data(
            title=report_title,
            product_name=product_name,
            product_version=product_version,
            tester=tester,
            test_date=test_date,
            page_target=page_target,
            test_scope=test_scope,
            evaluation_run_id=evaluation_run_id,
            evaluation_summary=evaluation_summary,
            execution_rows=_to_records(execution_rows),
            bug_rows=_to_records(bug_rows),
            suggestions_text=suggestions,
            conclusion=conclusion,
        )
        try:
            outputs = generate_report_outputs(report_data)
        except RuntimeError as error:
            st.error(str(error))
        else:
            st.session_state["generated_report_data"] = report_data
            st.session_state["generated_report_outputs"] = outputs

report_data = st.session_state.get("generated_report_data")
outputs = st.session_state.get("generated_report_outputs")
if report_data and outputs:
    st.divider()
    st.subheader("Markdown 预览")
    st.markdown(outputs["markdown"])
    st.text_area(
        "复制 Markdown 报告内容",
        value=outputs["markdown"],
        height=300,
    )

    download1, download2, download3 = st.columns(3)
    download1.download_button(
        "下载 Markdown",
        data=outputs["markdown"].encode("utf-8"),
        file_name="AI产品测试报告V1.md",
        mime="text/markdown",
        width="stretch",
    )
    download2.download_button(
        "下载 DOCX",
        data=outputs["docx"],
        file_name="AI产品测试报告V1.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        width="stretch",
    )
    download3.download_button(
        "下载 PDF",
        data=outputs["pdf"],
        file_name="AI产品测试报告V1.pdf",
        mime="application/pdf",
        width="stretch",
    )

    if st.button("保存报告记录", width="stretch"):
        record = repository.save_report_record(
            title=report_data.title,
            product_name=report_data.product_name,
            evaluation_run_id=report_data.evaluation_run_id,
            markdown_content=outputs["markdown"],
        )
        st.success(f"报告已保存，report_id={record.report_id}")
