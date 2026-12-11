from tasker_service.application.port.outbound.workflow_repository import WorkflowRepository
from tasker_service.application.service.saved_workflow import SavedWorkflow
from tasker_service.application.service.workflow_access import WorkflowAccess
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.service.workflow_rules import WorkflowRules


class GetWorkflow:
    def __init__(
        self, access: WorkflowAccess, workflows: WorkflowRepository, rules: WorkflowRules
    ) -> None:
        self._access = access
        self._workflows = workflows
        self._rules = rules

    async def handle(self, requester: Requester, workflow_id: str) -> SavedWorkflow:
        workflow = await self._access.seen(requester, workflow_id)
        return SavedWorkflow(
            workflow,
            self._rules.problems(workflow.graph),
            await self._workflows.schedule(workflow_id),
        )
