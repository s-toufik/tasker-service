from datetime import datetime
from typing import Protocol

from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.workflow.workflow_schedule import WorkflowSchedule


class ScheduleBook(Protocol):
    async def due(self, now: datetime, limit: int) -> tuple[WorkflowSchedule, ...]: ...

    async def fire(
        self, schedule: WorkflowSchedule, fired: WorkflowSchedule, run: Run | None
    ) -> bool: ...
