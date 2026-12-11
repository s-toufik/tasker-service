from tasker_service.application.port.inbound.save_workflow_port import WorkflowDraft
from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.service.saved_workflow import SavedWorkflow
from tasker_service.application.service.workflow_access import WorkflowAccess
from tasker_service.application.service.workflow_keeper import WorkflowKeeper
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.workflow.workflow import Workflow
from tasker_service.domain.service.card_catalog import CardCatalog


class SaveWorkflow:
    def __init__(
        self,
        access: WorkflowAccess,
        catalog: CardCatalog,
        keeper: WorkflowKeeper,
        clock: Clock,
    ) -> None:
        self._access = access
        self._catalog = catalog
        self._keeper = keeper
        self._clock = clock

    async def handle(self, requester: Requester, draft: WorkflowDraft) -> SavedWorkflow:
        graph = self._catalog.graph(draft.cards, draft.connections)
        now = self._clock.now()
        existing = await self._access.revisable(requester, draft.id)
        if existing is None:
            workflow = Workflow.created(
                draft.id, requester.user, draft.name, draft.description, graph, now
            )
        else:
            workflow = existing.revised(draft.name, draft.description, graph, now)
        return await self._keeper.keep(workflow)
