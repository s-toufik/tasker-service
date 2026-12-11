import uuid

from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.port.outbound.run_repository import RunRepository
from tasker_service.application.service.workflow_access import WorkflowAccess
from tasker_service.domain.exception.workflow_not_runnable_exception import (
    WorkflowNotRunnableException,
)
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_trigger import RunTrigger
from tasker_service.domain.model.workflow.workflow import WorkflowState
from tasker_service.domain.service.workflow_rules import WorkflowRules


class RunWorkflow:
    def __init__(
        self, access: WorkflowAccess, runs: RunRepository, rules: WorkflowRules, clock: Clock
    ) -> None:
        self._access = access
        self._runs = runs
        self._rules = rules
        self._clock = clock

    async def handle(self, requester: Requester, workflow_id: str) -> Run:
        workflow = await self._access.owned(requester, workflow_id)
        if workflow.state is not WorkflowState.ACTIVE:
            raise WorkflowNotRunnableException(f"The workflow is {workflow.state.value}")
        problems = self._rules.problems(workflow.graph)
        if problems:
            raise WorkflowNotRunnableException("The workflow is not finished", problems)
        run = Run.of_workflow(str(uuid.uuid4()), workflow, RunTrigger.MANUAL, self._clock.now())
        await self._runs.add(run)
        return run
