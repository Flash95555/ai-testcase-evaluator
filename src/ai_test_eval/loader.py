import json
from pathlib import Path
from typing import Any

import yaml


def load_jsonl(file_path: str | Path) -> list[dict[str, Any]]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as file:
        for line_no, line in enumerate(file, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSONL at line {line_no}: {error}") from error
            if not isinstance(record, dict):
                raise ValueError(f"Invalid JSONL at line {line_no}: expected an object")
            records.append(record)
    return records


def load_weights(file_path: str | Path) -> dict[str, float]:
    path = Path(file_path)
    with path.open("r", encoding="utf-8") as file:
        payload = yaml.safe_load(file)
    weights = payload.get("weights", {}) if isinstance(payload, dict) else {}
    if not weights or abs(sum(weights.values()) - 1.0) > 1e-9:
        raise ValueError("Metric weights must exist and sum to 1.0")
    return {name: float(value) for name, value in weights.items()}
