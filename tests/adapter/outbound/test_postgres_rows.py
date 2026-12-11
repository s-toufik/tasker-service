from datetime import timedelta

from pycraftcore.scheduling import CronSchedule

from tasker_service.adapter.constant.limits import MAX_STORED_OUTPUT_BYTES
from tasker_service.adapter.outbound.postgres.json_column import bounded_json
from tasker_service.adapter.outbound.postgres.postgres_tables import PostgresTables
from tasker_service.adapter.outbound.postgres.postgres_workflow_repository import (
    PostgresWorkflowRepository,
)
from tasker_service.adapter.outbound.postgres.run_row_mapper import (
    RUN_COLUMNS,
    STEP_COLUMNS,
    RunRowMapper,
)
from tasker_service.adapter.outbound.postgres.workflow_row_mapper import (
    WORKFLOW_COLUMNS,
    WorkflowRowMapper,
)
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_step import RunStep, StepStatus
from tasker_service.domain.model.run.run_trigger import RunTrigger
from tasker_service.domain.model.workflow.workflow import Workflow
from tasker_service.domain.model.workflow.workflow_schedule import WorkflowSchedule
from tests.adapter.recording_repository import RecordingRepository, loaded
from tests.cards import AT, CATALOG, card, link

TABLES = PostgresTables(
    "tasker.workflows",
    "tasker.schedules",
    "tasker.runs",
    "tasker.run_steps",
    "tasker.favorite_cards",
)
GRAPH = CATALOG.graph(
    [
        card("t", "trigger", start="schedule", cron="0 8 * * *", timezone="UTC"),
        card("g", "group", name="Body", cards=[card("d", "delay", seconds=1)], connections=[]),
        card("o", "output"),
    ],
    [link("t", "g"), link("g", "o")],
)
WORKFLOW = Workflow.created("wf-1", "you", "Morning", "Daily", GRAPH, AT)


def row(columns: str, parameters: tuple, jsonb: set[str]) -> dict:
    names = [name.strip() for name in columns.split(",")]
    values = dict(zip(names, parameters, strict=False))
    return {name: loaded(value) if name in jsonb else value for name, value in values.items()}


def test_a_workflow_comes_back_from_its_row() -> None:
    mapper = WorkflowRowMapper(CATALOG)

    stored = row(WORKFLOW_COLUMNS, mapper.parameters(WORKFLOW), {"cards", "connections"})

    assert mapper.workflow(stored) == WORKFLOW


def test_a_workflow_row_spells_its_state_as_the_table_accepts_it() -> None:
    stored = row(WORKFLOW_COLUMNS, WorkflowRowMapper(CATALOG).parameters(WORKFLOW), set())

    assert stored["state"] == "ACTIVE"


async def test_saving_without_a_schedule_removes_it_in_the_same_transaction() -> None:
    database = RecordingRepository()
    repository = PostgresWorkflowRepository(database, TABLES, WorkflowRowMapper(CATALOG))

    await repository.save(WORKFLOW, None)

    assert database.transactions == 1
    assert database.statements[0][0].startswith("INSERT INTO tasker.workflows")
    assert "WHERE tasker.workflows.owner = EXCLUDED.owner" in database.statements[0][0]
    assert database.statements[1] == (
        "DELETE FROM tasker.schedules WHERE workflow_id = %s",
        ("wf-1",),
    )


async def test_saving_a_schedule_keeps_its_last_run() -> None:
    database = RecordingRepository()
    repository = PostgresWorkflowRepository(database, TABLES, WorkflowRowMapper(CATALOG))
    schedule = WorkflowSchedule("wf-1", CronSchedule("0 8 * * *"), AT + timedelta(hours=1))

    await repository.save(WORKFLOW, schedule)

    statement, parameters = database.statements[1]
    assert statement.startswith("INSERT INTO tasker.schedules")
    assert "coalesce(EXCLUDED.last_run_at, tasker.schedules.last_run_at)" in statement
    assert parameters == ("wf-1", "0 8 * * *", "UTC", AT + timedelta(hours=1), None)


def test_a_queued_run_comes_back_from_its_row() -> None:
    mapper = RunRowMapper(CATALOG)
    run = Run.of_workflow("run-1", WORKFLOW, RunTrigger.SCHEDULE, AT)
    inserted = row(
        "id, workflow_id, workflow_version, name, owner, trigger, status, snapshot, requested_at",
        mapper.insert_parameters(run),
        {"snapshot"},
    )
    columns = [name.strip() for name in RUN_COLUMNS.split(",")]

    stored = {name: inserted.get(name) for name in columns}

    assert mapper.run(stored) == run


def test_a_step_with_a_text_output_comes_back_as_text() -> None:
    mapper = RunRowMapper(CATALOG)
    step = RunStep("run-1", "g/d", "delay", "Delay", StepStatus.RUNNING, AT).succeeded("done", AT)

    stored = row(STEP_COLUMNS, mapper.step_parameters(step), {"output"})

    assert mapper.step(stored) == step


def test_a_large_output_is_stored_as_a_preview() -> None:
    stored = loaded(bounded_json("x" * (MAX_STORED_OUTPUT_BYTES + 1)))

    assert stored["truncated"] is True
    assert stored["bytes"] > MAX_STORED_OUTPUT_BYTES
