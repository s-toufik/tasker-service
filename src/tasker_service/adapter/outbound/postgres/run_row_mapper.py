from collections.abc import Mapping
from typing import Any

from tasker_service.adapter.outbound.postgres.json_column import bounded_json, json_text
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_status import RunStatus
from tasker_service.domain.model.run.run_step import RunStep, StepStatus
from tasker_service.domain.model.run.run_summary import RunSummary
from tasker_service.domain.model.run.run_trigger import RunTrigger
from tasker_service.domain.service.card_catalog import CardCatalog

RUN_COLUMNS: str = (
    "id, workflow_id, workflow_version, name, owner, trigger, status, snapshot, output, error, "
    "worker, lease_until, cancel_requested_at, requested_at, started_at, finished_at"
)
SUMMARY_COLUMNS: str = (
    "id, workflow_id, workflow_version, name, owner, trigger, status, error, "
    "requested_at, started_at, finished_at"
)
STEP_COLUMNS: str = "run_id, card_path, kind, label, status, output, error, started_at, finished_at"


class RunRowMapper:
    def __init__(self, catalog: CardCatalog) -> None:
        self._catalog = catalog

    def insert(self, table: str) -> str:
        return (
            f"INSERT INTO {table} (id, workflow_id, workflow_version, name, owner, trigger, "
            "status, snapshot, requested_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)"
        )

    def insert_parameters(self, run: Run) -> tuple[Any, ...]:
        cards, connections = run.snapshot.documents()
        return (
            run.id,
            run.workflow_id,
            run.workflow_version,
            run.name,
            run.owner,
            run.trigger.value,
            run.status.value,
            json_text({"cards": cards, "connections": connections}),
            run.requested_at,
        )

    def run(self, row: Mapping[str, Any]) -> Run:
        snapshot = row["snapshot"]
        return Run(
            id=str(row["id"]),
            workflow_id=_text(row["workflow_id"]),
            workflow_version=row["workflow_version"],
            name=row["name"],
            owner=row["owner"],
            trigger=RunTrigger(row["trigger"]),
            status=RunStatus(row["status"]),
            snapshot=self._catalog.graph(snapshot["cards"], snapshot["connections"]),
            requested_at=row["requested_at"],
            output=row["output"],
            error=row["error"],
            worker=row["worker"],
            lease_until=row["lease_until"],
            cancel_requested_at=row["cancel_requested_at"],
            started_at=row["started_at"],
            finished_at=row["finished_at"],
        )

    def summary(self, row: Mapping[str, Any]) -> RunSummary:
        return RunSummary(
            str(row["id"]),
            _text(row["workflow_id"]),
            row["workflow_version"],
            row["name"],
            row["owner"],
            RunTrigger(row["trigger"]),
            RunStatus(row["status"]),
            row["error"],
            row["requested_at"],
            row["started_at"],
            row["finished_at"],
        )

    def settle_parameters(self, run: Run, expected: RunStatus) -> tuple[Any, ...]:
        return (
            run.status.value,
            bounded_json(run.output),
            run.error,
            run.lease_until,
            run.cancel_requested_at,
            run.finished_at,
            run.id,
            expected.value,
        )

    def step_parameters(self, step: RunStep) -> tuple[Any, ...]:
        return (
            step.run_id,
            step.card_path,
            step.kind,
            step.label,
            step.status.value,
            bounded_json(step.output),
            step.error,
            step.started_at,
            step.finished_at,
        )

    def step(self, row: Mapping[str, Any]) -> RunStep:
        return RunStep(
            str(row["run_id"]),
            row["card_path"],
            row["kind"],
            row["label"],
            StepStatus(row["status"]),
            row["started_at"],
            row["output"],
            row["error"],
            row["finished_at"],
        )


def _text(value: Any) -> str | None:
    return None if value is None else str(value)
