from pathlib import Path

import pytest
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
from ai_test_eval.db.repository import EvaluationRepository
from ai_test_eval.db.session import create_db_engine, init_db
from ai_test_eval.evaluator import evaluate_sample
from ai_test_eval.loader import load_jsonl


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLES = load_jsonl(PROJECT_ROOT / "data/eval_cases/testcase_generation_v1.jsonl")


@pytest.fixture
def engine(tmp_path: Path) -> Engine:
    database_path = tmp_path / "test.db"
    engine = create_db_engine(f"sqlite:///{database_path.as_posix()}")
    init_db(engine)
    return engine


def test_save_evaluation_persists_all_entities(engine: Engine) -> None:
    repository = EvaluationRepository(engine)
    sample = SAMPLES[1]
    result = evaluate_sample(sample)

    run = repository.save_evaluation(
        project_name="商城项目",
        sample=sample,
        result=result,
        prompt_version="prompt_v1",
        prompt_text="生成头像上传测试用例",
        model_name="model-a",
    )

    assert run.id is not None
    with Session(engine) as session:
        assert len(list(session.exec(select(Project)))) == 1
        assert len(list(session.exec(select(Requirement)))) == 1
        assert len(list(session.exec(select(Prompt)))) == 1
        assert len(list(session.exec(select(AIOutput)))) == 1
        assert len(list(session.exec(select(EvaluationRun)))) == 1


def test_history_filters_project_passed_and_failure_type(engine: Engine) -> None:
    repository = EvaluationRepository(engine)
    for sample in (SAMPLES[0], SAMPLES[1]):
        repository.save_evaluation(
            project_name="回归项目", sample=sample, result=evaluate_sample(sample)
        )

    project = repository.list_projects()[0]
    failed_rows = repository.list_evaluation_runs(
        project_id=project.id, passed=False, failure_type="low_coverage"
    )

    assert [row["sample_id"] for row in failed_rows] == ["LOGIN_001"]
    assert failed_rows[0]["details"]["coverage"]["coverage_items"]


def test_prompt_comparison_groups_runs_by_requirement(engine: Engine) -> None:
    repository = EvaluationRepository(engine)
    sample = SAMPLES[2]
    result = evaluate_sample(sample)
    for version, model in (("prompt_v1", "model-a"), ("prompt_v2", "model-b")):
        repository.save_evaluation(
            project_name="Prompt 项目",
            sample=sample,
            result=result,
            prompt_version=version,
            model_name=model,
        )

    requirement = repository.list_requirements()[0]
    rows = repository.prompt_comparison(requirement.id)

    assert {row["prompt_version"] for row in rows} == {"prompt_v1", "prompt_v2"}
    assert {row["model_name"] for row in rows} == {"model-a", "model-b"}
    assert all("coverage_score" in row and "hallucination_score" in row for row in rows)


def test_jsonl_import_and_export_preserves_v02_schema(engine: Engine) -> None:
    repository = EvaluationRepository(engine)
    source = SAMPLES[4]

    runs = repository.import_samples([source], project_name="导入项目")
    exported = repository.export_samples(project_id=runs[0].project_id)
    reparsed = repository.parse_jsonl_text(repository.to_jsonl(exported))

    assert len(reparsed) == 1
    assert reparsed[0]["id"] == source["id"]
    assert reparsed[0]["golden"] == source["golden"]
    assert reparsed[0]["expected_result"] == source["expected_result"]


def test_invalid_jsonl_import_reports_line_number(engine: Engine) -> None:
    repository = EvaluationRepository(engine)

    with pytest.raises(ValueError, match="line 2"):
        repository.parse_jsonl_text('{"id": "ok"}\nnot-json\n')


def test_save_report_record(engine: Engine) -> None:
    repository = EvaluationRepository(engine)

    record = repository.save_report_record(
        title="AI产品测试报告V1",
        product_name="ChatGPT",
        evaluation_run_id=None,
        markdown_content="# AI产品测试报告V1",
    )

    assert record.report_id is not None
    assert repository.list_report_records()[0].title == "AI产品测试报告V1"
    with Session(engine) as session:
        assert len(list(session.exec(select(ReportRecord)))) == 1


def test_database_url_can_be_overridden_by_environment(
    tmp_path: Path, monkeypatch
) -> None:
    database_path = tmp_path / "environment.db"
    monkeypatch.setenv(
        "AI_TEST_EVAL_DATABASE_URL", f"sqlite:///{database_path.as_posix()}"
    )

    environment_engine = create_db_engine()
    init_db(environment_engine)

    assert database_path.exists()
