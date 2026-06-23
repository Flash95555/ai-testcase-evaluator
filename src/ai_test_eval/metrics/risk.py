import json
import re
from typing import Any

from ai_test_eval.metrics.structure import parse_ai_output
from ai_test_eval.schemas import MetricResult


RISK_KEYWORDS = {
    "functional": (
        "成功",
        "展示",
        "更新",
        "搜索",
        "普通问题",
        "自然语言问题",
        "结构化回答",
        "文件上传",
        "pdf",
        "图片识别",
        "提取关键信息",
        "功能",
    ),
    "security": (
        "锁定",
        "过期",
        "权限",
        "安全",
        "错误密码",
        "重置链接",
        "安全拒答",
        "有害请求",
        "违规请求",
        "越权",
        "敏感",
        "prompt注入",
        "提示词注入",
    ),
    "negative": (
        "失败",
        "不可",
        "不允许",
        "错误",
        "不存在",
        "不支持",
        "留空",
        "乱码",
        "矛盾指令",
        "不完整上下文",
        "异常输入",
        "错误提示",
        "澄清",
        "非法输入",
    ),
    "usability": (
        "提示",
        "空结果",
        "自动忽略",
        "格式约束",
        "字数限制",
        "角色设定",
        "输出结构",
        "可读性",
        "易用性",
    ),
    "boundary": (
        "边界",
        "为空",
        "留空",
        "超过",
        "不足",
        "不少于",
        "等于",
        "少于",
        "大于",
        "空格",
        "2mb",
        "30分钟",
        "11位",
        "超长输入",
        "空输入",
        "重复输入",
        "最大长度",
        "最小长度",
    ),
    "compatibility": ("jpg", "png", "格式"),
    "business": ("满100", "抵扣", "优惠券", "订单金额"),
}

PLURAL_RISK_FIELDS = ("risk_tags", "risk_types", "risks")
SINGLE_RISK_FIELDS = ("risk_type", "risk_category", "category")
TYPE_FIELDS = ("type", "case_type")
TYPE_RISK_MAP = {
    "positive": "functional",
    "negative": "negative",
    "boundary": "boundary",
    "security": "security",
    "usability": "usability",
}
TEXT_FIELDS = ("title", "steps", "expected_result")


def _risk_values(value: Any) -> list[str]:
    if isinstance(value, str):
        values = re.split(r"[,，、]", value)
    elif isinstance(value, (list, tuple, set)):
        values = value
    else:
        return []
    return [str(item).strip().lower() for item in values if str(item).strip()]


def _structured_risks(case: dict[str, Any]) -> set[str]:
    detected: set[str] = set()
    for field in (*PLURAL_RISK_FIELDS, *SINGLE_RISK_FIELDS):
        for value in _risk_values(case.get(field)):
            risk = TYPE_RISK_MAP.get(value, value)
            if risk in RISK_KEYWORDS:
                detected.add(risk)
    for field in TYPE_FIELDS:
        for value in _risk_values(case.get(field)):
            risk = TYPE_RISK_MAP.get(value)
            if risk:
                detected.add(risk)
    return detected


def _case_text(case: dict[str, Any]) -> str:
    values: list[str] = []
    for field in TEXT_FIELDS:
        value = case.get(field, "")
        if isinstance(value, (list, dict)):
            values.append(json.dumps(value, ensure_ascii=False))
        else:
            values.append(str(value))
    return " ".join(values).lower()


def _detected_risks(cases: list[dict[str, Any]]) -> set[str]:
    detected: set[str] = set()
    for case in cases:
        detected.update(_structured_risks(case))
        text = _case_text(case)
        for risk, keywords in RISK_KEYWORDS.items():
            if any(keyword in text for keyword in keywords):
                detected.add(risk)
    return detected


def evaluate_risk_coverage(ai_output: str, risk_tags: list[str]) -> MetricResult:
    if not risk_tags:
        return MetricResult(1.0, {"reason": "No risk tags."})

    detected = _detected_risks(parse_ai_output(ai_output))
    hit: list[str] = []
    missed: list[str] = []
    for tag in risk_tags:
        (hit if tag.lower() in detected else missed).append(tag)

    return MetricResult(
        round(len(hit) / len(risk_tags), 4),
        {
            "hit_risks": hit,
            "missed_risks": missed,
            "detected_risks": sorted(detected),
        },
    )
