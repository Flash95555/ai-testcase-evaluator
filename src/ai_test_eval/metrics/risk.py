import json

from ai_test_eval.metrics.structure import parse_ai_output
from ai_test_eval.schemas import MetricResult


RISK_KEYWORDS = {
    "security": ("锁定", "过期", "权限", "安全", "错误密码", "重置链接"),
    "boundary": ("边界", "为空", "留空", "超过", "不足", "不少于", "等于", "少于", "大于", "空格", "2mb", "30分钟", "11位"),
    "negative": ("失败", "不可", "不允许", "错误", "不存在", "不支持", "留空"),
    "compatibility": ("jpg", "png", "格式"),
    "business": ("满100", "抵扣", "优惠券", "订单金额"),
    "usability": ("提示", "空结果", "自动忽略"),
    "functional": ("成功", "展示", "更新", "搜索"),
}


def evaluate_risk_coverage(ai_output: str, risk_tags: list[str]) -> MetricResult:
    text = json.dumps(parse_ai_output(ai_output), ensure_ascii=False).lower()
    if not risk_tags:
        return MetricResult(1.0, {"reason": "No risk tags."})

    hit: list[str] = []
    missed: list[str] = []
    for tag in risk_tags:
        keywords = RISK_KEYWORDS.get(tag, ())
        (hit if any(keyword in text for keyword in keywords) else missed).append(tag)

    return MetricResult(
        round(len(hit) / len(risk_tags), 4),
        {"hit_risks": hit, "missed_risks": missed},
    )
