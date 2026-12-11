import uuid

from pycraftcore.scheduling import Calendar, InvalidScheduleException

from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.port.outbound.schedule_book import ScheduleBook
from tasker_service.application.port.outbound.workflow_repository import WorkflowRepository
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_trigger import RunTrigger
from tasker_service.domain.model.workflow.workflow import WorkflowState
from tasker_service.domain.model.workflow.workflow_schedule import WorkflowSchedule
from tasker_service.domain.service.workflow_rules import WorkflowRules

DUE_BATCH: int = 50


class StartDueRuns:
    def __init__(
        self,
        book: ScheduleBook,
        workflows: WorkflowRepository,
        rules: WorkflowRules,
        calendar: Calendar,
        clock: Clock,
    ) -> None:
        self._book = book
        self._workflows = workflows
        self._rules = rules
        self._calendar = calendar
        self._clock = clock

    async def handle(self) -> int:
        now = self._clock.now()
        started = 0
        for schedule in await self._book.due(now, DUE_BATCH):
            run = await self._run(schedule)
            fired = self._fired(schedule, run is not None)
            if await self._book.fire(schedule, fired, run) and run is not None:
                started += 1
        return started

    async def _run(self, schedule: WorkflowSchedule) -> Run | None:
        workflow = await self._workflows.find(schedule.workflow_id)
        if workflow is None or workflow.state is not WorkflowState.ACTIVE:
            return None
        if workflow.schedule != schedule.cron or self._rules.problems(workflow.graph):
            return None
        return Run.of_workflow(str(uuid.uuid4()), workflow, RunTrigger.SCHEDULE, self._clock.now())

    def _fired(self, schedule: WorkflowSchedule, runnable: bool) -> WorkflowSchedule:
        if not runnable:
            return schedule.disarmed()
        now = self._clock.now()
        try:
            return schedule.fired(now, self._calendar.next_after(schedule.cron, now))
        except InvalidScheduleException:
            return schedule.disarmed()
