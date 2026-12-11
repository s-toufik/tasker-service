from tasker_service.application.port.outbound.workflow_repository import WorkflowRepository
from tasker_service.application.service.run_canceller import RunCanceller
from tasker_service.application.service.workflow_access import WorkflowAccess
from tasker_service.domain.model.access.requester import Requester


class DeleteWorkflow:
    def __init__(
        self, access: WorkflowAccess, workflows: WorkflowRepository, canceller: RunCanceller
    ) -> None:
        self._access = access
        self._workflows = workflows
        self._canceller = canceller

    async def handle(self, requester: Requester, workflow_id: str) -> None:
        workflow = await self._access.managed(requester, workflow_id)
        await self._canceller.cancel_all(workflow.id)
        await self._workflows.delete(workflow.id)
