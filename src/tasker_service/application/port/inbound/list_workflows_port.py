from typing import Protocol

from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.workflow.workflow import WorkflowState
from tasker_service.domain.model.workflow.workflow_summary import WorkflowSummary


class ListWorkflowsPort(Protocol):
    async def handle(
        self, requester: Requester, owner: str | None, state: WorkflowState | None
    ) -> tuple[WorkflowSummary, ...]: ...
