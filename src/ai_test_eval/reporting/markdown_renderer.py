from ai_test_eval.reporting.schemas import ReportData


def _cell(value: object) -> str:
    return str(value or "-").replace("|", "\\|").replace("\n", "<br>")


def _result_label(value: object) -> str:
    if isinstance(value, bool):
        return "通过" if value else "未通过"
    return _cell(value)


def render_markdown_report(report_data: ReportData) -> str:
    summary = report_data.evaluation_summary
    metric_scores = summary.get("metric_scores", {})
    failure_types = summary.get("failure_types", [])

    lines = [
        f"# {report_data.title}",
        "",
        "## 一、测试概述",
        "",
        "| 项目 | 内容 |",
        "|---|---|",
        f"| 被测产品 | {_cell(report_data.product_name)} |",
        f"| 产品版本 | {_cell(report_data.product_version)} |",
        f"| 测试人员 | {_cell(report_data.tester)} |",
        f"| 测试日期 | {_cell(report_data.test_date)} |",
        f"| 页数目标 | {_cell(report_data.page_target)} |",
        "",
        "## 二、测试范围",
        "",
    ]
    lines.extend(f"- {scope}" for scope in report_data.test_scope)
    if not report_data.test_scope:
        lines.append("- 未填写")

    lines.extend(
        [
            "",
            "## 三、测试用例质量评测结果",
            "",
            "| 指标 | 结果 |",
            "|---|---|",
            f"| 关联评测 ID | {_cell(report_data.evaluation_run_id)} |",
            f"| 综合得分 | {_cell(summary.get('overall_score'))} |",
            f"| 质量门禁 | {_result_label(summary.get('passed', '未填写'))} |",
            f"| 失败类型 | {_cell(', '.join(failure_types) if failure_types else '无')} |",
        ]
    )
    for name, score in metric_scores.items():
        lines.append(f"| {name} | {_cell(score)} |")

    lines.extend(
        [
            "",
            "## 四、测试执行结果",
            "",
            "| 模块 | 测试项 | 结果 | 实际表现 | 备注 |",
            "|---|---|---|---|---|",
        ]
    )
    if report_data.execution_items:
        for item in report_data.execution_items:
            lines.append(
                f"| {_cell(item.module)} | {_cell(item.test_item)} | "
                f"{_cell(item.result)} | {_cell(item.actual)} | {_cell(item.remark)} |"
            )
    else:
        lines.append("| - | 尚未记录人工执行结果 | 未执行 | - | - |")

    lines.extend(
        [
            "",
            "## 五、Bug记录",
            "",
            "| Bug ID | 描述 | 严重程度 | 复现步骤 | 实际结果 | 预期结果 | 建议 |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    if report_data.bugs:
        for bug in report_data.bugs:
            lines.append(
                f"| {_cell(bug.bug_id)} | {_cell(bug.description)} | "
                f"{_cell(bug.severity)} | {_cell(bug.steps)} | "
                f"{_cell(bug.actual_result)} | {_cell(bug.expected_result)} | "
                f"{_cell(bug.suggestion)} |"
            )
    else:
        lines.append("| - | 本次未记录 Bug | - | - | - | - | - |")

    lines.extend(["", "## 六、改进建议", ""])
    if report_data.suggestions:
        lines.extend(
            f"{index}. {suggestion}"
            for index, suggestion in enumerate(report_data.suggestions, start=1)
        )
    else:
        lines.append("暂无补充建议。")

    lines.extend(
        [
            "",
            "## 七、测试结论",
            "",
            report_data.conclusion,
            "",
        ]
    )
    return "\n".join(lines)
