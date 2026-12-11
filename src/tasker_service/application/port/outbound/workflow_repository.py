from typing import Protocol

from tasker_service.domain.model.workflow.workflow import Workflow, WorkflowState
from tasker_service.domain.model.workflow.workflow_schedule import WorkflowSchedule
from tasker_service.domain.model.workflow.workflow_summary import WorkflowSummary


class WorkflowRepository(Protocol):
    async def find(self, workflow_id: str) -> Workflow | None: ...

    async def schedule(self, workflow_id: str) -> WorkflowSchedule | None: ...

    async def summaries(
        self, owner: str, state: WorkflowState | None
    ) -> tuple[WorkflowSummary, ...]: ...

    async def save(self, workflow: Workflow, schedule: WorkflowSchedule | None) -> None: ...

    async def delete(self, workflow_id: str) -> None: ...
