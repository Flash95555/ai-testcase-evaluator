import html
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from ai_test_eval.reporting.schemas import ReportData


def _register_chinese_font() -> str:
    font_name = "AITestChinese"
    if font_name in pdfmetrics.getRegisteredFontNames():
        return font_name
    candidates = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
    ]
    for path in candidates:
        if path.exists():
            try:
                pdfmetrics.registerFont(TTFont(font_name, str(path), subfontIndex=0))
                return font_name
            except Exception:
                continue
    try:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    except Exception as error:
        raise RuntimeError(
            "未找到可用中文字体。请安装微软雅黑、黑体或 Noto Sans CJK 后重试。"
        ) from error
    return "STSong-Light"


def _text(value: object) -> str:
    return html.escape(str(value or "-"), quote=False).replace("\n", "<br/>")


def export_pdf_report(report_data: ReportData) -> bytes:
    font_name = _register_chinese_font()
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=15 * mm,
        title=report_data.title,
        author=report_data.tester,
    )
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "ChineseBody",
        parent=styles["BodyText"],
        fontName=font_name,
        fontSize=9,
        leading=13,
        spaceAfter=5,
    )
    title = ParagraphStyle(
        "ChineseTitle",
        parent=body,
        fontSize=20,
        leading=25,
        textColor=colors.HexColor("#1F4D78"),
        alignment=TA_CENTER,
        spaceAfter=10,
    )
    heading = ParagraphStyle(
        "ChineseHeading",
        parent=body,
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#2E74B5"),
        spaceBefore=8,
        spaceAfter=5,
    )
    small = ParagraphStyle(
        "ChineseSmall",
        parent=body,
        fontSize=7.5,
        leading=10,
        spaceAfter=0,
    )

    def p(value: object, style=body) -> Paragraph:
        return Paragraph(_text(value), style)

    def table(headers, rows, widths):
        data = [[p(header, small) for header in headers]]
        data.extend([[p(value, small) for value in row] for row in rows])
        result = LongTable(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        result.setStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2F4F7")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1F4D78")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B8C0CC")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
        return result

    summary = report_data.evaluation_summary
    story = [
        p(report_data.title, title),
        table(
            ["基本信息", "内容"],
            [
                ["被测产品", report_data.product_name],
                ["产品版本", report_data.product_version],
                ["测试人员", report_data.tester],
                ["测试日期", report_data.test_date],
                ["页数目标", report_data.page_target],
            ],
            [38 * mm, 140 * mm],
        ),
        p("一、测试范围", heading),
        p("、".join(report_data.test_scope) or "未填写"),
        p("二、测试用例质量评测结果", heading),
    ]
    summary_rows = [
        ["关联评测 ID", report_data.evaluation_run_id or "-"],
        ["综合得分", summary.get("overall_score", "-")],
        ["质量门禁", "通过" if summary.get("passed") is True else "未通过"],
        ["失败类型", ", ".join(summary.get("failure_types", [])) or "无"],
    ]
    summary_rows.extend(
        [name, score] for name, score in summary.get("metric_scores", {}).items()
    )
    story.extend(
        [
            table(["指标", "结果"], summary_rows, [45 * mm, 133 * mm]),
            p("三、测试执行结果", heading),
        ]
    )
    execution_rows = [
        [item.module, item.test_item, item.result, item.actual, item.remark]
        for item in report_data.execution_items
    ] or [["-", "尚未记录人工执行结果", "未执行", "-", "-"]]
    story.extend(
        [
            table(
                ["模块", "测试项", "结果", "实际表现", "备注"],
                execution_rows,
                [23 * mm, 40 * mm, 20 * mm, 58 * mm, 37 * mm],
            ),
            p("四、Bug记录", heading),
        ]
    )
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
    story.extend(
        [
            table(
                ["Bug ID", "严重度", "描述", "复现与建议"],
                bug_rows,
                [20 * mm, 18 * mm, 48 * mm, 92 * mm],
            ),
            p("五、改进建议", heading),
        ]
    )
    for index, suggestion in enumerate(report_data.suggestions, start=1):
        story.append(p(f"{index}. {suggestion}"))
    if not report_data.suggestions:
        story.append(p("暂无补充建议。"))
    story.extend([p("六、测试结论", heading), p(report_data.conclusion), Spacer(1, 2 * mm)])

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(font_name, 7.5)
        canvas.setFillColor(colors.HexColor("#6B7280"))
        canvas.drawCentredString(A4[0] / 2, 8 * mm, f"第 {doc.page} 页")
        canvas.restoreState()

    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
