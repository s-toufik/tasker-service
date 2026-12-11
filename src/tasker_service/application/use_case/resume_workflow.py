from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.service.saved_workflow import SavedWorkflow
from tasker_service.application.service.workflow_access import WorkflowAccess
from tasker_service.application.service.workflow_keeper import WorkflowKeeper
from tasker_service.domain.model.access.requester import Requester


class ResumeWorkflow:
    def __init__(self, access: WorkflowAccess, keeper: WorkflowKeeper, clock: Clock) -> None:
        self._access = access
        self._keeper = keeper
        self._clock = clock

    async def handle(self, requester: Requester, workflow_id: str) -> SavedWorkflow:
        workflow = await self._access.managed(requester, workflow_id)
        return await self._keeper.keep(workflow.resumed(self._clock.now()))
