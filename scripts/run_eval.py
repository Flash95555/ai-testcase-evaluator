import argparse
import json
from pathlib import Path

from ai_test_eval.evaluator import FAILURE_TYPES, evaluate_sample
from ai_test_eval.loader import load_jsonl, load_weights


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = PROJECT_ROOT / "data/eval_cases/testcase_generation_v1.jsonl"
DEFAULT_WEIGHTS = PROJECT_ROOT / "configs/metric_weights.yaml"
DEFAULT_REPORT = PROJECT_ROOT / "reports/eval_report.json"


def build_report(dataset_path: Path, weights_path: Path) -> dict:
    samples = load_jsonl(dataset_path)
    weights = load_weights(weights_path)
    results = [evaluate_sample(sample, weights).to_dict() for sample in samples]
    failure_summary = {
        failure_type: {
            "count": sum(failure_type in result["failure_types"] for result in results),
            "sample_ids": [
                result["sample_id"]
                for result in results
                if failure_type in result["failure_types"]
            ],
        }
        for failure_type in FAILURE_TYPES
    }
    return {
        "dataset": str(dataset_path),
        "total": len(results),
        "passed": sum(result["passed"] for result in results),
        "failed": sum(not result["passed"] for result in results),
        "average_score": round(
            sum(result["overall_score"] for result in results) / len(results), 4
        ) if results else 0.0,
        "failure_summary": failure_summary,
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate AI-generated test cases")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--fail-on-quality-gate", action="store_true")
    args = parser.parse_args()

    report = build_report(args.dataset, args.weights)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if args.fail_on_quality_gate and report["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
