from tasker_service.application.port.outbound.workflow_repository import WorkflowRepository
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.workflow.workflow import WorkflowState
from tasker_service.domain.model.workflow.workflow_summary import WorkflowSummary
from tasker_service.domain.service.access_policy import AccessPolicy


class ListWorkflows:
    def __init__(self, workflows: WorkflowRepository, policy: AccessPolicy) -> None:
        self._workflows = workflows
        self._policy = policy

    async def handle(
        self, requester: Requester, owner: str | None, state: WorkflowState | None
    ) -> tuple[WorkflowSummary, ...]:
        owner = owner or requester.user
        self._policy.ensure_sees(requester, owner)
        return await self._workflows.summaries(owner, state)
