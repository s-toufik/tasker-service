from pycraftcore.repository.port import AsyncRepository, AsyncTransactionalRepository

from tasker_service.adapter.outbound.postgres.postgres_tables import PostgresTables
from tasker_service.adapter.outbound.postgres.workflow_row_mapper import (
    SCHEDULE_COLUMNS,
    WORKFLOW_COLUMNS,
    WorkflowRowMapper,
)
from tasker_service.domain.model.workflow.workflow import Workflow, WorkflowState
from tasker_service.domain.model.workflow.workflow_schedule import WorkflowSchedule
from tasker_service.domain.model.workflow.workflow_summary import WorkflowSummary


class PostgresWorkflowRepository:
    def __init__(
        self,
        repository: AsyncTransactionalRepository,
        tables: PostgresTables,
        mapper: WorkflowRowMapper,
    ) -> None:
        self._repository = repository
        self._tables = tables
        self._mapper = mapper

    async def find(self, workflow_id: str) -> Workflow | None:
        rows = await self._repository.execute(
            f"SELECT {WORKFLOW_COLUMNS} FROM {self._tables.workflows} WHERE id = %s",
            (workflow_id,),
        )
        return self._mapper.workflow(rows[0]) if rows else None

    async def schedule(self, workflow_id: str) -> WorkflowSchedule | None:
        rows = await self._repository.execute(
            f"SELECT {SCHEDULE_COLUMNS} FROM {self._tables.schedules} WHERE workflow_id = %s",
            (workflow_id,),
        )
        return self._mapper.schedule(rows[0]) if rows else None

    async def summaries(
        self, owner: str, state: WorkflowState | None
    ) -> tuple[WorkflowSummary, ...]:
        rows = await self._repository.execute(
            "SELECT w.id, w.owner, w.name, w.description, w.state, w.version, w.updated_at, "
            f"s.next_run_at, s.last_run_at FROM {self._tables.workflows} w "
            f"LEFT JOIN {self._tables.schedules} s ON s.workflow_id = w.id "
            "WHERE w.owner = %s AND (%s::text IS NULL OR w.state = %s) "
            "ORDER BY w.updated_at DESC",
            (owner, state.value if state else None, state.value if state else None),
        )
        return tuple(self._mapper.summary(row) for row in rows)

    async def save(self, workflow: Workflow, schedule: WorkflowSchedule | None) -> None:
        async with self._repository.transaction() as transaction:
            await self._save_workflow(transaction, workflow)
            if schedule is None:
                await transaction.execute(
                    f"DELETE FROM {self._tables.schedules} WHERE workflow_id = %s",
                    (workflow.id,),
                )
            else:
                await self._save_schedule(transaction, schedule)

    async def delete(self, workflow_id: str) -> None:
        await self._repository.execute(
            f"DELETE FROM {self._tables.workflows} WHERE id = %s", (workflow_id,)
        )

    async def _save_workflow(self, transaction: AsyncRepository, workflow: Workflow) -> None:
        await transaction.execute(
            f"INSERT INTO {self._tables.workflows} ({WORKFLOW_COLUMNS}) "
            "VALUES (%s, %s, %s, %s, %s::jsonb, %s::jsonb, %s, %s, %s, %s) "
            "ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, "
            "description = EXCLUDED.description, cards = EXCLUDED.cards, "
            "connections = EXCLUDED.connections, state = EXCLUDED.state, "
            "version = EXCLUDED.version, updated_at = EXCLUDED.updated_at "
            f"WHERE {self._tables.workflows}.owner = EXCLUDED.owner",
            self._mapper.parameters(workflow),
        )

    async def _save_schedule(
        self, transaction: AsyncRepository, schedule: WorkflowSchedule
    ) -> None:
        await transaction.execute(
            f"INSERT INTO {self._tables.schedules} ({SCHEDULE_COLUMNS}) "
            "VALUES (%s, %s, %s, %s, %s) "
            "ON CONFLICT (workflow_id) DO UPDATE SET cron = EXCLUDED.cron, "
            "timezone = EXCLUDED.timezone, next_run_at = EXCLUDED.next_run_at, "
            f"last_run_at = coalesce(EXCLUDED.last_run_at, {self._tables.schedules}.last_run_at)",
            self._mapper.schedule_parameters(schedule),
        )
