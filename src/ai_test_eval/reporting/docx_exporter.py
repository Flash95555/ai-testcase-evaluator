from io import BytesIO

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from ai_test_eval.reporting.schemas import ReportData


BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
MUTED = RGBColor(90, 98, 108)
TABLE_WIDTH_DXA = 9360


def _set_run_font(run, size: float = 10.5, bold: bool = False, color=None) -> None:
    run.font.name = "Calibri"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(size)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def _set_cell_text(cell, value: object, *, bold: bool = False, size: float = 8.5) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.05
    run = paragraph.add_run(str(value or "-"))
    _set_run_font(run, size=size, bold=bold)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def _shade_cell(cell, fill: str) -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for side, value in (("top", 80), ("bottom", 80), ("start", 120), ("end", 120)):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def _set_table_geometry(table, widths: list[int]) -> None:
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.style = "Table Grid"
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.first_child_found_in("w:tblW")
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = tbl_pr.first_child_found_in("w:tblInd")
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), "120")
    tbl_ind.set(qn("w:type"), "dxa")

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        grid_col = OxmlElement("w:gridCol")
        grid_col.set(qn("w:w"), str(width))
        grid.append(grid_col)

    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            tc_w = cell._tc.get_or_add_tcPr().get_or_add_tcW()
            tc_w.set(qn("w:w"), str(width))
            tc_w.set(qn("w:type"), "dxa")
            _set_cell_margins(cell)


def _repeat_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def _style_table(table, widths: list[int], header: bool = True) -> None:
    _set_table_geometry(table, widths)
    if header:
        _repeat_header(table.rows[0])
        for cell in table.rows[0].cells:
            _shade_cell(cell, "F2F4F7")
            for run in cell.paragraphs[0].runs:
                _set_run_font(run, size=8.5, bold=True, color=DARK_BLUE)


def _add_heading(document, text: str) -> None:
    paragraph = document.add_paragraph(style="Heading 1")
    paragraph.paragraph_format.space_before = Pt(12)
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run(text)
    _set_run_font(run, size=13, bold=True, color=BLUE)


def _add_table(document, headers: list[str], rows: list[list[object]], widths: list[int]):
    table = document.add_table(rows=1, cols=len(headers))
    for cell, value in zip(table.rows[0].cells, headers):
        _set_cell_text(cell, value, bold=True)
    for values in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            _set_cell_text(cell, value)
    _style_table(table, widths)
    document.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def export_docx_report(report_data: ReportData) -> bytes:
    document = Document()
    section = document.sections[0]
    section.start_type = WD_SECTION.NEW_PAGE
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.1

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _set_run_font(header.add_run("AI PRODUCT TEST REPORT"), size=8.5, color=MUTED)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_run_font(
        footer.add_run(f"{report_data.product_name} | {report_data.test_date}"),
        size=8,
        color=MUTED,
    )

    title = document.add_paragraph()
    title.paragraph_format.space_before = Pt(4)
    title.paragraph_format.space_after = Pt(4)
    _set_run_font(title.add_run(report_data.title), size=22, bold=True, color=DARK_BLUE)
    subtitle = document.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(10)
    _set_run_font(
        subtitle.add_run(f"{report_data.product_name} · 测试日期 {report_data.test_date}"),
        size=11,
        color=MUTED,
    )

    metadata_rows = [
        ["被测产品", report_data.product_name],
        ["产品版本", report_data.product_version or "-"],
        ["测试人员", report_data.tester or "-"],
        ["测试日期", report_data.test_date],
        ["页数目标", report_data.page_target],
    ]
    _add_table(document, ["基本信息", "内容"], metadata_rows, [1800, 7560])

    _add_heading(document, "一、测试范围")
    for scope in report_data.test_scope or ["未填写"]:
        paragraph = document.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(2)
        _set_run_font(paragraph.add_run(scope), size=10)

    _add_heading(document, "二、测试用例质量评测结果")
    summary = report_data.evaluation_summary
    summary_rows = [
        ["关联评测 ID", report_data.evaluation_run_id or "-"],
        ["综合得分", summary.get("overall_score", "-")],
        ["质量门禁", "通过" if summary.get("passed") is True else "未通过"],
        ["失败类型", ", ".join(summary.get("failure_types", [])) or "无"],
    ]
    summary_rows.extend(
        [name, score] for name, score in summary.get("metric_scores", {}).items()
    )
    _add_table(document, ["指标", "结果"], summary_rows, [2500, 6860])

    _add_heading(document, "三、测试执行结果")
    execution_rows = [
        [item.module, item.test_item, item.result, item.actual, item.remark]
        for item in report_data.execution_items
    ] or [["-", "尚未记录人工执行结果", "未执行", "-", "-"]]
    _add_table(
        document,
        ["模块", "测试项", "结果", "实际表现", "备注"],
        execution_rows,
        [1300, 2000, 1000, 3060, 2000],
    )

    _add_heading(document, "四、Bug记录")
    bug_rows = [
        [
            bug.bug_id,
            bug.severity,
            bug.description,
            f"步骤：{bug.steps or '-'}\n实际：{bug.actual_result or '-'}\n"
            f"预期：{bug.expected_result or '-'}\n建议：{bug.suggestion or '-'}",
        ]
        for bug in report_data.bugs
    ] or [["-", "-", "本次未记录 Bug", "-"]]
    _add_table(
        document,
        ["Bug ID", "严重度", "描述", "复现与建议"],
        bug_rows,
        [900, 900, 2300, 5260],
    )

    _add_heading(document, "五、改进建议")
    if report_data.suggestions:
        for suggestion in report_data.suggestions:
            paragraph = document.add_paragraph(style="List Number")
            paragraph.paragraph_format.space_after = Pt(2)
            _set_run_font(paragraph.add_run(suggestion), size=10)
    else:
        document.add_paragraph("暂无补充建议。")

    _add_heading(document, "六、测试结论")
    conclusion = document.add_paragraph(report_data.conclusion)
    conclusion.paragraph_format.space_after = Pt(0)

    output = BytesIO()
    document.save(output)
    return output.getvalue()
