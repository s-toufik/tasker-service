from tasker_service.application.port.outbound.workflow_repository import WorkflowRepository
from tasker_service.domain.exception.workflow_not_found_exception import WorkflowNotFoundException
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.workflow.workflow import Workflow
from tasker_service.domain.service.access_policy import AccessPolicy


class WorkflowAccess:
    def __init__(self, workflows: WorkflowRepository, policy: AccessPolicy) -> None:
        self._workflows = workflows
        self._policy = policy

    async def seen(self, requester: Requester, workflow_id: str) -> Workflow:
        workflow = await self._workflows.find(workflow_id)
        if workflow is None or not self._policy.sees(requester, workflow.owner):
            raise WorkflowNotFoundException(f"No workflow {workflow_id}")
        return workflow

    async def revisable(self, requester: Requester, workflow_id: str) -> Workflow | None:
        workflow = await self._workflows.find(workflow_id)
        if workflow is None:
            return None
        if not self._policy.sees(requester, workflow.owner):
            raise WorkflowNotFoundException(f"No workflow {workflow_id}")
        self._policy.ensure_owner(requester, workflow.owner)
        return workflow

    async def managed(self, requester: Requester, workflow_id: str) -> Workflow:
        workflow = await self.seen(requester, workflow_id)
        self._policy.ensure_manages(requester, workflow.owner)
        return workflow

    async def owned(self, requester: Requester, workflow_id: str) -> Workflow:
        workflow = await self.seen(requester, workflow_id)
        self._policy.ensure_owner(requester, workflow.owner)
        return workflow
