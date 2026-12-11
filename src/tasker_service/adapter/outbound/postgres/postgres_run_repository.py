from datetime import datetime

from pycraftcore.repository.port import AsyncRepository

from tasker_service.adapter.outbound.postgres.postgres_tables import PostgresTables
from tasker_service.adapter.outbound.postgres.run_row_mapper import (
    RUN_COLUMNS,
    STEP_COLUMNS,
    SUMMARY_COLUMNS,
    RunRowMapper,
)
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_status import RunStatus
from tasker_service.domain.model.run.run_step import RunStep
from tasker_service.domain.model.run.run_summary import RunSummary

ACTIVE: list[str] = [status.value for status in RunStatus.active()]


class PostgresRunRepository:
    def __init__(
        self, repository: AsyncRepository, tables: PostgresTables, mapper: RunRowMapper
    ) -> None:
        self._repository = repository
        self._tables = tables
        self._mapper = mapper

    async def add(self, run: Run) -> None:
        await self._repository.execute(
            self._mapper.insert(self._tables.runs), self._mapper.insert_parameters(run)
        )

    async def find(self, run_id: str) -> Run | None:
        rows = await self._repository.execute(
            f"SELECT {RUN_COLUMNS} FROM {self._tables.runs} WHERE id = %s", (run_id,)
        )
        return self._mapper.run(rows[0]) if rows else None

    async def summaries(
        self, owner: str, workflow_id: str | None, status: RunStatus | None, limit: int
    ) -> tuple[RunSummary, ...]:
        status_value = status.value if status else None
        rows = await self._repository.execute(
            f"SELECT {SUMMARY_COLUMNS} FROM {self._tables.runs} WHERE owner = %s "
            "AND (%s::uuid IS NULL OR workflow_id = %s::uuid) "
            "AND (%s::text IS NULL OR status = %s) "
            "ORDER BY requested_at DESC LIMIT %s",
            (owner, workflow_id, workflow_id, status_value, status_value, limit),
        )
        return tuple(self._mapper.summary(row) for row in rows)

    async def active(self, workflow_id: str) -> tuple[Run, ...]:
        rows = await self._repository.execute(
            f"SELECT {RUN_COLUMNS} FROM {self._tables.runs} "
            "WHERE workflow_id = %s AND status = ANY(%s) ORDER BY requested_at",
            (workflow_id, ACTIVE),
        )
        return tuple(self._mapper.run(row) for row in rows)

    async def settle(self, run: Run, expected: RunStatus) -> bool:
        rows = await self._repository.execute(
            f"UPDATE {self._tables.runs} SET status = %s, output = %s::jsonb, error = %s, "
            "lease_until = %s, cancel_requested_at = %s, finished_at = %s "
            "WHERE id = %s AND status = %s RETURNING id",
            self._mapper.settle_parameters(run, expected),
        )
        return bool(rows)

    async def request_cancel(self, run: Run) -> bool:
        rows = await self._repository.execute(
            f"UPDATE {self._tables.runs} SET cancel_requested_at = "
            "coalesce(cancel_requested_at, %s) WHERE id = %s AND status = ANY(%s) RETURNING id",
            (run.cancel_requested_at, run.id, ACTIVE),
        )
        return bool(rows)

    async def cancel_requested(self, run_id: str) -> bool:
        rows = await self._repository.execute(
            f"SELECT cancel_requested_at IS NOT NULL AS asked FROM {self._tables.runs} "
            "WHERE id = %s",
            (run_id,),
        )
        return bool(rows and rows[0]["asked"])

    async def steps(self, run_id: str) -> tuple[RunStep, ...]:
        rows = await self._repository.execute(
            f"SELECT {STEP_COLUMNS} FROM {self._tables.run_steps} WHERE run_id = %s "
            "ORDER BY started_at, card_path",
            (run_id,),
        )
        return tuple(self._mapper.step(row) for row in rows)

    async def record(self, step: RunStep) -> None:
        await self._repository.execute(
            f"INSERT INTO {self._tables.run_steps} ({STEP_COLUMNS}) "
            "VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s) "
            "ON CONFLICT (run_id, card_path) DO UPDATE SET status = EXCLUDED.status, "
            "output = EXCLUDED.output, error = EXCLUDED.error, finished_at = EXCLUDED.finished_at",
            self._mapper.step_parameters(step),
        )

    async def purge(self, finished_before: datetime) -> int:
        rows = await self._repository.execute(
            f"DELETE FROM {self._tables.runs} WHERE finished_at < %s RETURNING id",
            (finished_before,),
        )
        return len(rows)
