from collections.abc import Mapping
from typing import Any

from pycraftcore.repository.port import AsyncRepository

from tasker_service.adapter.outbound.postgres.postgres_tables import PostgresTables
from tasker_service.domain.model.owner.owner_summary import OwnerSummary
from tasker_service.domain.model.run.run_status import RunStatus


class PostgresOwnerDirectory:
    def __init__(self, repository: AsyncRepository, tables: PostgresTables) -> None:
        self._repository = repository
        self._tables = tables

    async def owners(self) -> tuple[OwnerSummary, ...]:
        rows = await self._repository.execute(
            "SELECT owner, sum(workflows) AS workflows, sum(runs) AS runs, "
            "sum(active_runs) AS active_runs, max(last_run_at) AS last_run_at FROM ("
            "SELECT owner, 1 AS workflows, 0 AS runs, 0 AS active_runs, "
            f"NULL::timestamptz AS last_run_at FROM {self._tables.workflows} "
            "UNION ALL SELECT owner, 0, 1, CASE WHEN status = ANY(%s) THEN 1 ELSE 0 END, "
            f"requested_at FROM {self._tables.runs}"
            ") AS activity GROUP BY owner ORDER BY owner",
            ([status.value for status in RunStatus.active()],),
        )
        return tuple(_summary(row) for row in rows)


def _summary(row: Mapping[str, Any]) -> OwnerSummary:
    return OwnerSummary(
        row["owner"],
        int(row["workflows"]),
        int(row["runs"]),
        int(row["active_runs"]),
        row["last_run_at"],
    )
