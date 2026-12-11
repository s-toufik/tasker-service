import asyncio
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any

from tasker_service.domain.model.card.card_work import (
    AgentQuestion,
    CodeExecution,
    HttpAnswer,
    HttpRequest,
    NotificationRequest,
)
from tasker_service.domain.model.favorite.favorite_card import FavoriteCard
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_status import RunStatus
from tasker_service.domain.model.run.run_step import RunStep
from tasker_service.domain.model.run.run_summary import RunSummary
from tasker_service.domain.model.workflow.workflow import Workflow, WorkflowState
from tasker_service.domain.model.workflow.workflow_schedule import WorkflowSchedule
from tasker_service.domain.model.workflow.workflow_summary import WorkflowSummary
from tests.cards import AT


class FixedClock:
    def __init__(self, now: datetime = AT) -> None:
        self.current = now

    def now(self) -> datetime:
        return self.current


class NoSleep:
    def __init__(self) -> None:
        self.slept: list[float] = []

    async def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        await asyncio.sleep(0)


class InMemoryWorkflows:
    def __init__(self) -> None:
        self.workflows: dict[str, Workflow] = {}
        self.schedules: dict[str, WorkflowSchedule] = {}

    async def find(self, workflow_id: str) -> Workflow | None:
        return self.workflows.get(workflow_id)

    async def schedule(self, workflow_id: str) -> WorkflowSchedule | None:
        return self.schedules.get(workflow_id)

    async def summaries(
        self, owner: str, state: WorkflowState | None
    ) -> tuple[WorkflowSummary, ...]:
        return tuple(
            WorkflowSummary(
                w.id, w.owner, w.name, w.description, w.state, w.version, w.updated_at, None, None
            )
            for w in self.workflows.values()
            if w.owner == owner and (state is None or w.state is state)
        )

    async def save(self, workflow: Workflow, schedule: WorkflowSchedule | None) -> None:
        self.workflows[workflow.id] = workflow
        if schedule is None:
            self.schedules.pop(workflow.id, None)
        else:
            self.schedules[workflow.id] = schedule

    async def delete(self, workflow_id: str) -> None:
        self.workflows.pop(workflow_id, None)
        self.schedules.pop(workflow_id, None)


class InMemoryRuns:
    def __init__(self) -> None:
        self.runs: dict[str, Run] = {}
        self.recorded: list[RunStep] = []
        self.cancels: set[str] = set()

    async def add(self, run: Run) -> None:
        self.runs[run.id] = run

    async def find(self, run_id: str) -> Run | None:
        return self.runs.get(run_id)

    async def summaries(self, owner, workflow_id, status, limit) -> tuple[RunSummary, ...]:
        return tuple(
            RunSummary(
                r.id,
                r.workflow_id,
                r.workflow_version,
                r.name,
                r.owner,
                r.trigger,
                r.status,
                r.error,
                r.requested_at,
                r.started_at,
                r.finished_at,
            )
            for r in self.runs.values()
            if r.owner == owner and (workflow_id is None or r.workflow_id == workflow_id)
        )[:limit]

    async def active(self, workflow_id: str) -> tuple[Run, ...]:
        return tuple(
            r for r in self.runs.values() if r.workflow_id == workflow_id and not r.status.settled
        )

    async def settle(self, run: Run, expected: RunStatus) -> bool:
        if self.runs[run.id].status is not expected:
            return False
        self.runs[run.id] = run
        return True

    async def request_cancel(self, run: Run) -> bool:
        self.cancels.add(run.id)
        self.runs[run.id] = run
        return True

    async def cancel_requested(self, run_id: str) -> bool:
        return run_id in self.cancels

    async def steps(self, run_id: str) -> tuple[RunStep, ...]:
        latest: dict[str, RunStep] = {}
        for step in self.recorded:
            if step.run_id == run_id:
                latest[step.card_path] = step
        return tuple(latest.values())

    async def record(self, step: RunStep) -> None:
        self.recorded.append(step)

    async def purge(self, finished_before: datetime) -> int:
        old = [
            r.id for r in self.runs.values() if r.finished_at and r.finished_at < finished_before
        ]
        for run_id in old:
            del self.runs[run_id]
        return len(old)


class InMemoryQueue:
    def __init__(self, runs: InMemoryRuns, clock: FixedClock) -> None:
        self._runs = runs
        self._clock = clock
        self.renewals = 0
        self.lost = False
        self.expired_ids: tuple[str, ...] = ()

    async def claim(self, worker: str) -> str | None:
        for run in sorted(self._runs.runs.values(), key=lambda r: r.requested_at):
            if run.status is RunStatus.QUEUED:
                self._runs.runs[run.id] = replace(
                    run,
                    status=RunStatus.RUNNING,
                    worker=worker,
                    started_at=self._clock.now(),
                    lease_until=self._clock.now() + timedelta(seconds=30),
                )
                return run.id
        return None

    async def renew(self, worker: str, item_id: str) -> bool:
        self.renewals += 1
        return not self.lost

    async def expired(self, limit: int) -> tuple[str, ...]:
        return self.expired_ids


class InMemoryBook:
    def __init__(self, workflows: InMemoryWorkflows, runs: InMemoryRuns) -> None:
        self._workflows = workflows
        self._runs = runs

    async def due(self, now: datetime, limit: int) -> tuple[WorkflowSchedule, ...]:
        return tuple(
            s
            for s in self._workflows.schedules.values()
            if s.next_run_at is not None and s.next_run_at <= now
        )[:limit]

    async def fire(
        self, schedule: WorkflowSchedule, fired: WorkflowSchedule, run: Run | None
    ) -> bool:
        if self._workflows.schedules.get(schedule.workflow_id) != schedule:
            return False
        self._workflows.schedules[schedule.workflow_id] = fired
        if run is not None:
            await self._runs.add(run)
        return True


class FakeHttp:
    def __init__(self, status: int = 200, body: Any = None) -> None:
        self.answer = HttpAnswer(status, body)
        self.calls: list[HttpRequest] = []

    async def call(self, request: HttpRequest) -> HttpAnswer:
        self.calls.append(request)
        return self.answer


class FakeCode:
    async def execute(self, execution: CodeExecution) -> Any:
        if execution.script == "fail":
            raise RuntimeError("boom")
        if execution.script == "hang":
            await asyncio.sleep(3600)
        return (
            {"doubled": execution.input * 2}
            if isinstance(execution.input, int)
            else execution.input
        )


class FakeAgents:
    async def ask(self, question: AgentQuestion) -> str:
        return f"{question.agent} says hi"


class RecordingOutbox:
    def __init__(self) -> None:
        self.requests: list[NotificationRequest] = []

    async def request(self, notification: NotificationRequest) -> None:
        self.requests.append(notification)


class InMemoryFavorites:
    def __init__(self) -> None:
        self.favorites: dict[str, FavoriteCard] = {}

    async def of_owner(self, owner: str) -> tuple[FavoriteCard, ...]:
        return tuple(f for f in self.favorites.values() if f.owner == owner)

    async def find(self, favorite_id: str) -> FavoriteCard | None:
        return self.favorites.get(favorite_id)

    async def add(self, favorite: FavoriteCard) -> None:
        self.favorites[favorite.id] = favorite

    async def delete(self, favorite_id: str) -> None:
        self.favorites.pop(favorite_id, None)
