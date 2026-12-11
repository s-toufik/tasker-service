from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.service.run_canceller import RunCanceller
from tasker_service.application.service.saved_workflow import SavedWorkflow
from tasker_service.application.service.workflow_access import WorkflowAccess
from tasker_service.application.service.workflow_keeper import WorkflowKeeper
from tasker_service.domain.model.access.requester import Requester


class ArchiveWorkflow:
    def __init__(
        self,
        access: WorkflowAccess,
        keeper: WorkflowKeeper,
        canceller: RunCanceller,
        clock: Clock,
    ) -> None:
        self._access = access
        self._keeper = keeper
        self._canceller = canceller
        self._clock = clock

    async def handle(self, requester: Requester, workflow_id: str) -> SavedWorkflow:
        workflow = await self._access.managed(requester, workflow_id)
        saved = await self._keeper.keep(workflow.archived(self._clock.now()))
        await self._canceller.cancel_all(workflow.id)
        return saved
