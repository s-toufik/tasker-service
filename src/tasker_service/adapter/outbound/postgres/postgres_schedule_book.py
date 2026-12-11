from datetime import datetime

from pycraftcore.repository.port import AsyncTransactionalRepository

from tasker_service.adapter.outbound.postgres.postgres_tables import PostgresTables
from tasker_service.adapter.outbound.postgres.run_row_mapper import RunRowMapper
from tasker_service.adapter.outbound.postgres.workflow_row_mapper import (
    SCHEDULE_COLUMNS,
    WorkflowRowMapper,
)
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.workflow.workflow_schedule import WorkflowSchedule


class PostgresScheduleBook:
    def __init__(
        self,
        repository: AsyncTransactionalRepository,
        tables: PostgresTables,
        schedules: WorkflowRowMapper,
        runs: RunRowMapper,
    ) -> None:
        self._repository = repository
        self._tables = tables
        self._schedules = schedules
        self._runs = runs

    async def due(self, now: datetime, limit: int) -> tuple[WorkflowSchedule, ...]:
        rows = await self._repository.execute(
            f"SELECT {SCHEDULE_COLUMNS} FROM {self._tables.schedules} "
            "WHERE next_run_at <= %s ORDER BY next_run_at LIMIT %s",
            (now, limit),
        )
        return tuple(self._schedules.schedule(row) for row in rows)

    async def fire(
        self, schedule: WorkflowSchedule, fired: WorkflowSchedule, run: Run | None
    ) -> bool:
        async with self._repository.transaction() as transaction:
            rows = await transaction.execute(
                f"UPDATE {self._tables.schedules} SET next_run_at = %s, last_run_at = %s "
                "WHERE workflow_id = %s AND next_run_at = %s RETURNING workflow_id",
                (fired.next_run_at, fired.last_run_at, schedule.workflow_id, schedule.next_run_at),
            )
            if not rows:
                return False
            if run is not None:
                await transaction.execute(
                    self._runs.insert(self._tables.runs), self._runs.insert_parameters(run)
                )
            return True
