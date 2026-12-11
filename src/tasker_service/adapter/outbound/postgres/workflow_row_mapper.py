from collections.abc import Mapping
from typing import Any

from pycraftcore.scheduling import CronSchedule

from tasker_service.adapter.outbound.postgres.json_column import json_text
from tasker_service.domain.model.workflow.workflow import Workflow, WorkflowState
from tasker_service.domain.model.workflow.workflow_schedule import WorkflowSchedule
from tasker_service.domain.model.workflow.workflow_summary import WorkflowSummary
from tasker_service.domain.service.card_catalog import CardCatalog

WORKFLOW_COLUMNS: str = (
    "id, owner, name, description, cards, connections, state, version, created_at, updated_at"
)
SCHEDULE_COLUMNS: str = "workflow_id, cron, timezone, next_run_at, last_run_at"


class WorkflowRowMapper:
    def __init__(self, catalog: CardCatalog) -> None:
        self._catalog = catalog

    def parameters(self, workflow: Workflow) -> tuple[Any, ...]:
        cards, connections = workflow.graph.documents()
        return (
            workflow.id,
            workflow.owner,
            workflow.name,
            workflow.description,
            json_text(cards),
            json_text(connections),
            workflow.state.value,
            workflow.version,
            workflow.created_at,
            workflow.updated_at,
        )

    def workflow(self, row: Mapping[str, Any]) -> Workflow:
        return Workflow(
            str(row["id"]),
            row["owner"],
            row["name"],
            row["description"],
            self._catalog.graph(row["cards"], row["connections"]),
            WorkflowState(row["state"]),
            int(row["version"]),
            row["created_at"],
            row["updated_at"],
        )

    def summary(self, row: Mapping[str, Any]) -> WorkflowSummary:
        return WorkflowSummary(
            str(row["id"]),
            row["owner"],
            row["name"],
            row["description"],
            WorkflowState(row["state"]),
            int(row["version"]),
            row["updated_at"],
            row["next_run_at"],
            row["last_run_at"],
        )

    def schedule_parameters(self, schedule: WorkflowSchedule) -> tuple[Any, ...]:
        return (
            schedule.workflow_id,
            schedule.cron.expression,
            schedule.cron.timezone,
            schedule.next_run_at,
            schedule.last_run_at,
        )

    def schedule(self, row: Mapping[str, Any]) -> WorkflowSchedule:
        return WorkflowSchedule(
            str(row["workflow_id"]),
            CronSchedule(row["cron"], row["timezone"]),
            row["next_run_at"],
            row["last_run_at"],
        )
