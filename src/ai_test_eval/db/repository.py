import json
from typing import Any

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from ai_test_eval.db.models import (
    AIOutput,
    EvaluationRun,
    Project,
    Prompt,
    ReportRecord,
    Requirement,
)
from ai_test_eval.evaluator import evaluate_sample
from ai_test_eval.schemas import EvaluationResult


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _json_load(value: str) -> Any:
    return json.loads(value)


class EvaluationRepository:
    def __init__(self, engine: Engine):
        self.engine = engine

    def list_projects(self) -> list[Project]:
        with Session(self.engine) as session:
            return list(session.exec(select(Project).order_by(Project.name)))

    def list_requirements(self, project_id: int | None = None) -> list[Requirement]:
        with Session(self.engine) as session:
            statement = select(Requirement)
            if project_id is not None:
                statement = statement.where(Requirement.project_id == project_id)
            return list(session.exec(statement.order_by(Requirement.created_at.desc())))

    def save_evaluation(
        self,
        *,
        project_name: str,
        sample: dict[str, Any],
        result: EvaluationResult,
        prompt_version: str = "manual",
        prompt_text: str = "",
        model_name: str = "unknown",
    ) -> EvaluationRun:
        with Session(self.engine) as session:
            project = session.exec(select(Project).where(Project.name == project_name)).first()
            if project is None:
                project = Project(name=project_name)
                session.add(project)
                session.flush()

            requirement = session.exec(
                select(Requirement).where(
                    Requirement.project_id == project.id,
                    Requirement.sample_id == sample["id"],
                )
            ).first()
            expected_result = sample.get(
                "expected_result",
                {
                    "should_pass": result.passed,
                    "expected_failure_types": result.failure_types,
                },
            )
            if requirement is None:
                requirement = Requirement(
                    project_id=project.id,
                    sample_id=sample["id"],
                    feature=sample["feature"],
                    requirement_text=sample.get("requirement_text", sample.get("requirement", "")),
                    risk_tags_json=_json_dump(sample.get("risk_tags", [])),
                    golden_json=_json_dump(sample["golden"]),
                    expected_result_json=_json_dump(expected_result),
                )
                session.add(requirement)
                session.flush()
            else:
                requirement.feature = sample["feature"]
                requirement.requirement_text = sample.get(
                    "requirement_text", sample.get("requirement", "")
                )
                requirement.risk_tags_json = _json_dump(sample.get("risk_tags", []))
                requirement.golden_json = _json_dump(sample["golden"])
                requirement.expected_result_json = _json_dump(expected_result)

            prompt = session.exec(
                select(Prompt).where(
                    Prompt.requirement_id == requirement.id,
                    Prompt.prompt_version == prompt_version,
                )
            ).first()
            if prompt is None:
                prompt = Prompt(
                    requirement_id=requirement.id,
                    prompt_version=prompt_version,
                    prompt_text=prompt_text,
                )
                session.add(prompt)
                session.flush()
            elif prompt_text:
                prompt.prompt_text = prompt_text

            ai_output = AIOutput(
                requirement_id=requirement.id,
                prompt_id=prompt.id,
                model_name=model_name,
                output_text=sample["ai_output"],
            )
            session.add(ai_output)
            session.flush()

            result_dict = result.to_dict()
            run = EvaluationRun(
                project_id=project.id,
                requirement_id=requirement.id,
                prompt_id=prompt.id,
                ai_output_id=ai_output.id,
                passed=result.passed,
                failure_types_json=_json_dump(result.failure_types),
                overall_score=result.overall_score,
                coverage_score=result.metric_scores["coverage"],
                hallucination_score=result.metric_scores["hallucination"],
                metric_scores_json=_json_dump(result.metric_scores),
                quality_gate_json=_json_dump(result.quality_gate),
                details_json=_json_dump(result_dict["details"]),
            )
            session.add(run)
            session.commit()
            session.refresh(run)
            return run

    def list_evaluation_runs(
        self,
        *,
        project_id: int | None = None,
        passed: bool | None = None,
        failure_type: str | None = None,
    ) -> list[dict[str, Any]]:
        with Session(self.engine) as session:
            statement = select(EvaluationRun)
            if project_id is not None:
                statement = statement.where(EvaluationRun.project_id == project_id)
            if passed is not None:
                statement = statement.where(EvaluationRun.passed == passed)
            runs = list(session.exec(statement.order_by(EvaluationRun.created_at.desc())))
            rows = [self._run_row(session, run) for run in runs]
        if failure_type:
            rows = [row for row in rows if failure_type in row["failure_types"]]
        return rows

    def get_evaluation_run(self, run_id: int) -> dict[str, Any] | None:
        with Session(self.engine) as session:
            run = session.get(EvaluationRun, run_id)
            return self._run_row(session, run) if run else None

    def prompt_comparison(self, requirement_id: int) -> list[dict[str, Any]]:
        with Session(self.engine) as session:
            runs = list(
                session.exec(
                    select(EvaluationRun)
                    .where(EvaluationRun.requirement_id == requirement_id)
                    .order_by(EvaluationRun.created_at.desc())
                )
            )
            return [self._comparison_row(session, run) for run in runs]

    def save_report_record(
        self,
        *,
        title: str,
        product_name: str,
        evaluation_run_id: int | None,
        markdown_content: str,
    ) -> ReportRecord:
        with Session(self.engine) as session:
            record = ReportRecord(
                title=title,
                product_name=product_name,
                evaluation_run_id=evaluation_run_id,
                markdown_content=markdown_content,
            )
            session.add(record)
            session.commit()
            session.refresh(record)
            return record

    def list_report_records(self) -> list[ReportRecord]:
        with Session(self.engine) as session:
            return list(
                session.exec(
                    select(ReportRecord).order_by(ReportRecord.created_at.desc())
                )
            )

    def import_samples(
        self, samples: list[dict[str, Any]], project_name: str = "JSONL Import"
    ) -> list[EvaluationRun]:
        runs: list[EvaluationRun] = []
        for sample in samples:
            result = evaluate_sample(sample)
            runs.append(
                self.save_evaluation(
                    project_name=project_name,
                    sample=sample,
                    result=result,
                    prompt_version=str(sample.get("prompt_version", "dataset_import")),
                    model_name=str(sample.get("model_name", "dataset")),
                )
            )
        return runs

    def export_samples(self, project_id: int | None = None) -> list[dict[str, Any]]:
        rows = self.list_evaluation_runs(project_id=project_id)
        samples: list[dict[str, Any]] = []
        with Session(self.engine) as session:
            for row in rows:
                requirement = session.get(Requirement, row["requirement_id"])
                ai_output = session.get(AIOutput, row["ai_output_id"])
                samples.append(
                    {
                        "id": requirement.sample_id,
                        "feature": requirement.feature,
                        "requirement": requirement.requirement_text,
                        "risk_tags": _json_load(requirement.risk_tags_json),
                        "golden": _json_load(requirement.golden_json),
                        "ai_output": ai_output.output_text,
                        "expected_result": _json_load(requirement.expected_result_json),
                    }
                )
        return samples

    @staticmethod
    def to_jsonl(samples: list[dict[str, Any]]) -> str:
        return "".join(f"{_json_dump(sample)}\n" for sample in samples)

    @staticmethod
    def parse_jsonl_text(text: str) -> list[dict[str, Any]]:
        samples: list[dict[str, Any]] = []
        for line_no, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSONL at line {line_no}: {error}") from error
            if not isinstance(item, dict):
                raise ValueError(f"Invalid JSONL at line {line_no}: expected an object")
            samples.append(item)
        return samples

    @staticmethod
    def _run_row(session: Session, run: EvaluationRun) -> dict[str, Any]:
        project = session.get(Project, run.project_id)
        requirement = session.get(Requirement, run.requirement_id)
        prompt = session.get(Prompt, run.prompt_id) if run.prompt_id else None
        ai_output = session.get(AIOutput, run.ai_output_id)
        return {
            "id": run.id,
            "project_id": run.project_id,
            "project": project.name,
            "requirement_id": run.requirement_id,
            "sample_id": requirement.sample_id,
            "feature": requirement.feature,
            "prompt_version": prompt.prompt_version if prompt else "",
            "model_name": ai_output.model_name,
            "ai_output_id": run.ai_output_id,
            "passed": run.passed,
            "failure_types": _json_load(run.failure_types_json),
            "overall_score": run.overall_score,
            "coverage_score": run.coverage_score,
            "hallucination_score": run.hallucination_score,
            "metric_scores": _json_load(run.metric_scores_json),
            "quality_gate": _json_load(run.quality_gate_json),
            "details": _json_load(run.details_json),
            "created_at": run.created_at,
        }

    @staticmethod
    def _comparison_row(session: Session, run: EvaluationRun) -> dict[str, Any]:
        prompt = session.get(Prompt, run.prompt_id) if run.prompt_id else None
        ai_output = session.get(AIOutput, run.ai_output_id)
        return {
            "run_id": run.id,
            "prompt_version": prompt.prompt_version if prompt else "",
            "model_name": ai_output.model_name,
            "overall_score": run.overall_score,
            "coverage_score": run.coverage_score,
            "hallucination_score": run.hallucination_score,
            "passed": run.passed,
            "created_at": run.created_at,
        }
