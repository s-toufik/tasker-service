from datetime import datetime

from pycraftcore.scheduling import Calendar

from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.port.outbound.workflow_repository import WorkflowRepository
from tasker_service.application.service.saved_workflow import SavedWorkflow
from tasker_service.domain.model.workflow.workflow import Workflow, WorkflowState
from tasker_service.domain.model.workflow.workflow_schedule import WorkflowSchedule
from tasker_service.domain.service.workflow_rules import WorkflowRules


class WorkflowKeeper:
    def __init__(
        self,
        workflows: WorkflowRepository,
        rules: WorkflowRules,
        calendar: Calendar,
        clock: Clock,
    ) -> None:
        self._workflows = workflows
        self._rules = rules
        self._calendar = calendar
        self._clock = clock

    def review(self, workflow: Workflow, last_run_at: datetime | None = None) -> SavedWorkflow:
        problems = self._rules.problems(workflow.graph)
        cron = workflow.schedule
        if cron is None:
            return SavedWorkflow(workflow, problems, None)
        armed = workflow.state is WorkflowState.ACTIVE and not problems
        next_run_at = self._calendar.next_after(cron, self._clock.now()) if armed else None
        schedule = WorkflowSchedule(workflow.id, cron, next_run_at, last_run_at)
        return SavedWorkflow(workflow, problems, schedule)

    async def keep(self, workflow: Workflow) -> SavedWorkflow:
        previous = await self._workflows.schedule(workflow.id)
        saved = self.review(workflow, previous.last_run_at if previous else None)
        await self._workflows.save(saved.workflow, saved.schedule)
        return saved
