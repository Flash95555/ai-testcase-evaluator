from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Project(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    created_at: datetime = Field(default_factory=utc_now, index=True)


class Requirement(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    sample_id: str = Field(index=True)
    feature: str
    requirement_text: str
    risk_tags_json: str
    golden_json: str
    expected_result_json: str
    created_at: datetime = Field(default_factory=utc_now, index=True)


class Prompt(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    requirement_id: int = Field(foreign_key="requirement.id", index=True)
    prompt_version: str = Field(index=True)
    prompt_text: str = ""
    created_at: datetime = Field(default_factory=utc_now, index=True)


class AIOutput(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    requirement_id: int = Field(foreign_key="requirement.id", index=True)
    prompt_id: int | None = Field(default=None, foreign_key="prompt.id", index=True)
    model_name: str = Field(default="unknown", index=True)
    output_text: str
    created_at: datetime = Field(default_factory=utc_now, index=True)


class EvaluationRun(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    requirement_id: int = Field(foreign_key="requirement.id", index=True)
    prompt_id: int | None = Field(default=None, foreign_key="prompt.id", index=True)
    ai_output_id: int = Field(foreign_key="aioutput.id", index=True)
    passed: bool = Field(index=True)
    failure_types_json: str
    overall_score: float
    coverage_score: float
    hallucination_score: float
    metric_scores_json: str
    quality_gate_json: str
    details_json: str
    created_at: datetime = Field(default_factory=utc_now, index=True)


class ReportRecord(SQLModel, table=True):
    report_id: int | None = Field(default=None, primary_key=True)
    title: str
    product_name: str = Field(index=True)
    evaluation_run_id: int | None = Field(
        default=None, foreign_key="evaluationrun.id", index=True
    )
    markdown_content: str
    created_at: datetime = Field(default_factory=utc_now, index=True)
