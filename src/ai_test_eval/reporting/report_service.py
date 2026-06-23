from datetime import date
from typing import Any

from ai_test_eval.reporting.markdown_renderer import render_markdown_report
from ai_test_eval.reporting.schemas import BugItem, ExecutionItem, ReportData


def _automatic_conclusion(execution_items: list[ExecutionItem], bugs: list[BugItem]) -> str:
    executed = [item for item in execution_items if item.result != "未执行"]
    failed = [item for item in executed if item.result == "失败"]
    partial = [item for item in executed if item.result == "部分通过"]
    if not executed:
        return (
            "当前尚未形成足够的人工执行证据，暂不建议据此判断产品整体质量。"
            "建议完成关键场景执行、记录实际结果并复测后再形成正式结论。"
        )
    if failed or partial or bugs:
        return (
            f"本次共执行 {len(executed)} 项测试，其中失败 {len(failed)} 项、"
            f"部分通过 {len(partial)} 项，并记录 {len(bugs)} 个 Bug。"
            "建议优先处理已发现问题并完成回归测试。该结论仅适用于本次测试范围和样本。"
        )
    return (
        f"本次共执行 {len(executed)} 项测试，未记录失败项或 Bug。"
        "当前结果仅反映本次测试范围和样本，仍建议补充更多异常、安全和长期稳定性验证。"
    )


def build_report_data(
    *,
    title: str = "AI产品测试报告V1",
    product_name: str,
    product_version: str = "",
    tester: str = "",
    test_date: str | date = "",
    page_target: str = "2页以内",
    test_scope: list[str] | None = None,
    evaluation_run_id: int | None = None,
    evaluation_summary: dict[str, Any] | None = None,
    execution_rows: list[dict[str, Any]] | None = None,
    bug_rows: list[dict[str, Any]] | None = None,
    suggestions_text: str = "",
    conclusion: str = "",
) -> ReportData:
    execution_items = [
        ExecutionItem(
            module=str(row.get("module", "")).strip(),
            test_item=str(row.get("test_item", "")).strip(),
            result=str(row.get("result", "未执行")),
            actual=str(row.get("actual", "")).strip(),
            remark=str(row.get("remark", "")).strip(),
        )
        for row in (execution_rows or [])
        if str(row.get("module", "")).strip()
        or str(row.get("test_item", "")).strip()
    ]
    bugs = [
        BugItem(
            bug_id=str(row.get("bug_id", "")).strip(),
            description=str(row.get("description", "")).strip(),
            severity=str(row.get("severity", "Medium")),
            steps=str(row.get("steps", "")).strip(),
            actual_result=str(row.get("actual_result", "")).strip(),
            expected_result=str(row.get("expected_result", "")).strip(),
            suggestion=str(row.get("suggestion", "")).strip(),
        )
        for row in (bug_rows or [])
        if str(row.get("bug_id", "")).strip()
        or str(row.get("description", "")).strip()
    ]
    suggestions = [
        line.strip() for line in suggestions_text.splitlines() if line.strip()
    ]
    final_conclusion = conclusion.strip() or _automatic_conclusion(execution_items, bugs)
    return ReportData(
        title=title.strip() or "AI产品测试报告V1",
        product_name=product_name.strip(),
        product_version=product_version.strip(),
        tester=tester.strip(),
        test_date=str(test_date),
        page_target=page_target,
        test_scope=test_scope or [],
        evaluation_run_id=evaluation_run_id,
        evaluation_summary=evaluation_summary or {},
        execution_items=execution_items,
        bugs=bugs,
        suggestions=suggestions,
        conclusion=final_conclusion,
    )


def generate_report_outputs(report_data: ReportData) -> dict[str, str | bytes]:
    try:
        from ai_test_eval.reporting.docx_exporter import export_docx_report
        from ai_test_eval.reporting.pdf_exporter import export_pdf_report
    except ModuleNotFoundError as error:
        raise RuntimeError(
            "缺少报告导出依赖。请停止 Streamlit 后，在启动它的同一 Python 环境中执行："
            "python -m pip install -e .，然后重新启动工作台。"
        ) from error
    return {
        "markdown": render_markdown_report(report_data),
        "docx": export_docx_report(report_data),
        "pdf": export_pdf_report(report_data),
    }
