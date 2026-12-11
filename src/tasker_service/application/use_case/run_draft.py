import uuid

from tasker_service.application.port.inbound.run_draft_port import DraftRun
from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.port.outbound.run_repository import RunRepository
from tasker_service.domain.exception.workflow_not_runnable_exception import (
    WorkflowNotRunnableException,
)
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.workflow.workflow import checked_name
from tasker_service.domain.service.card_catalog import CardCatalog
from tasker_service.domain.service.workflow_rules import WorkflowRules


class RunDraft:
    def __init__(
        self, runs: RunRepository, catalog: CardCatalog, rules: WorkflowRules, clock: Clock
    ) -> None:
        self._runs = runs
        self._catalog = catalog
        self._rules = rules
        self._clock = clock

    async def handle(self, requester: Requester, draft: DraftRun) -> Run:
        graph = self._catalog.graph(draft.cards, draft.connections)
        problems = self._rules.problems(graph)
        if problems:
            raise WorkflowNotRunnableException("The draft is not finished", problems)
        run = Run.of_draft(
            str(uuid.uuid4()), requester.user, checked_name(draft.name), graph, self._clock.now()
        )
        await self._runs.add(run)
        return run
