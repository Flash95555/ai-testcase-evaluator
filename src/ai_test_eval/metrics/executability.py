from ai_test_eval.metrics.structure import parse_ai_output
from ai_test_eval.schemas import MetricResult


VAGUE_WORDS = ("正常", "符合预期", "测试通过", "系统正确处理", "结果正确")


def evaluate_executability(ai_output: str) -> MetricResult:
    cases = parse_ai_output(ai_output)
    if not cases:
        return MetricResult(0.0, {"reason": "No valid test cases."})

    passed = 0
    problems: list[dict[str, object]] = []
    for case in cases:
        steps = case.get("steps")
        expected = str(case.get("expected_result", "")).strip()
        checks = {
            "has_clear_steps": isinstance(steps, list) and len(steps) >= 2,
            "has_clear_expected": len(expected) >= 6,
            "is_not_vague": not any(word in expected for word in VAGUE_WORDS),
        }
        if all(checks.values()):
            passed += 1
        else:
            problems.append({"case_id": case.get("id", "UNKNOWN"), **checks})

    return MetricResult(
        round(passed / len(cases), 4),
        {"passed_case_count": passed, "problem_cases": problems},
    )
