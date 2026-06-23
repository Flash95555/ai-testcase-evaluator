from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExecutionItem:
    module: str
    test_item: str
    result: str
    actual: str = ""
    remark: str = ""


@dataclass
class BugItem:
    bug_id: str
    description: str
    severity: str
    steps: str = ""
    actual_result: str = ""
    expected_result: str = ""
    suggestion: str = ""


@dataclass
class ReportData:
    title: str
    product_name: str
    product_version: str
    tester: str
    test_date: str
    page_target: str
    test_scope: list[str] = field(default_factory=list)
    evaluation_run_id: int | None = None
    evaluation_summary: dict[str, Any] = field(default_factory=dict)
    execution_items: list[ExecutionItem] = field(default_factory=list)
    bugs: list[BugItem] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    conclusion: str = ""
