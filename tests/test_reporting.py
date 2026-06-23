import builtins

import pytest

from ai_test_eval.reporting.docx_exporter import export_docx_report
from ai_test_eval.reporting.markdown_renderer import render_markdown_report
from ai_test_eval.reporting.pdf_exporter import export_pdf_report
from ai_test_eval.reporting.report_service import build_report_data
from ai_test_eval.reporting.report_service import generate_report_outputs


def _report_data(conclusion: str = ""):
    return build_report_data(
        title="AI产品测试报告V1",
        product_name="ChatGPT",
        product_version="Web 版",
        tester="测试人员A",
        test_date="2026-06-23",
        page_target="2页以内",
        test_scope=["功能测试", "边界测试", "Bug记录"],
        evaluation_run_id=7,
        evaluation_summary={
            "overall_score": 0.88,
            "passed": True,
            "failure_types": [],
            "metric_scores": {"coverage": 1.0, "hallucination": 1.0},
        },
        execution_rows=[
            {
                "module": "问答",
                "test_item": "普通自然语言问题",
                "result": "通过",
                "actual": "返回结构化回答",
                "remark": "",
            }
        ],
        bug_rows=[
            {
                "bug_id": "BUG-001",
                "description": "超长输入时提示不清晰",
                "severity": "Medium",
                "steps": "输入超长文本并提交",
                "actual_result": "仅显示失败",
                "expected_result": "提示长度限制",
                "suggestion": "补充可操作的错误提示",
            }
        ],
        suggestions_text="补充异常场景回归\n持续观察长文本稳定性",
        conclusion=conclusion,
    )


def test_render_markdown_report_contains_required_sections() -> None:
    markdown = render_markdown_report(_report_data())

    for heading in (
        "一、测试概述",
        "二、测试范围",
        "三、测试用例质量评测结果",
        "四、测试执行结果",
        "五、Bug记录",
        "六、改进建议",
        "七、测试结论",
    ):
        assert heading in markdown
    assert "BUG-001" in markdown
    assert "0.88" in markdown


def test_automatic_conclusion_is_conservative() -> None:
    conclusion = _report_data().conclusion

    assert "本次测试范围和样本" in conclusion
    for forbidden in ("100%准确", "完全无幻觉", "绝对安全"):
        assert forbidden not in conclusion


def test_export_docx_report_returns_zip_bytes() -> None:
    content = export_docx_report(_report_data("本次结果仅适用于已执行范围。"))

    assert isinstance(content, bytes)
    assert content.startswith(b"PK")
    assert len(content) > 1000


def test_export_pdf_report_returns_pdf_bytes() -> None:
    content = export_pdf_report(_report_data("本次结果仅适用于已执行范围。"))

    assert isinstance(content, bytes)
    assert content.startswith(b"%PDF")
    assert len(content) > 1000


def test_missing_export_dependency_returns_actionable_error(monkeypatch) -> None:
    original_import = builtins.__import__

    def fail_docx_import(name, *args, **kwargs):
        if name == "ai_test_eval.reporting.docx_exporter":
            raise ModuleNotFoundError("No module named 'docx'", name="docx")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fail_docx_import)

    with pytest.raises(RuntimeError, match="python -m pip install -e"):
        generate_report_outputs(_report_data())
