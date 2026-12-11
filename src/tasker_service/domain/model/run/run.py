from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from tasker_service.domain.exception.illegal_run_transition_exception import (
    IllegalRunTransitionException,
)
from tasker_service.domain.model.card.card_graph import CardGraph
from tasker_service.domain.model.card.card_scope import RunContext
from tasker_service.domain.model.run.run_outcome import RunOutcome
from tasker_service.domain.model.run.run_status import RunStatus
from tasker_service.domain.model.run.run_trigger import RunTrigger
from tasker_service.domain.model.workflow.workflow import Workflow


@dataclass(frozen=True, slots=True)
class Run:
    id: str
    workflow_id: str | None
    workflow_version: int | None
    name: str
    owner: str
    trigger: RunTrigger
    status: RunStatus
    snapshot: CardGraph
    requested_at: datetime
    output: Any = None
    error: str | None = None
    worker: str | None = None
    lease_until: datetime | None = None
    cancel_requested_at: datetime | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None

    @classmethod
    def of_workflow(cls, id: str, workflow: Workflow, trigger: RunTrigger, at: datetime) -> Run:
        return cls(
            id,
            workflow.id,
            workflow.version,
            workflow.name,
            workflow.owner,
            trigger,
            RunStatus.QUEUED,
            workflow.graph,
            at,
        )

    @classmethod
    def of_draft(cls, id: str, owner: str, name: str, graph: CardGraph, at: datetime) -> Run:
        return cls(id, None, None, name, owner, RunTrigger.MANUAL, RunStatus.QUEUED, graph, at)

    def context(self) -> RunContext:
        return RunContext(
            self.id,
            self.workflow_id,
            self.owner,
            self.trigger.value,
            self.started_at or self.requested_at,
        )

    @property
    def cancelling(self) -> bool:
        return self.cancel_requested_at is not None and not self.status.settled

    def cancel_requested(self, at: datetime) -> Run:
        if self.status.settled:
            raise IllegalRunTransitionException(f"The run is already {self.status.value}")
        if self.status is RunStatus.QUEUED:
            return self.finished(RunOutcome.cancelled("Cancelled before it started"), at)
        return replace(self, cancel_requested_at=self.cancel_requested_at or at)

    def finished(self, outcome: RunOutcome, at: datetime) -> Run:
        if not self.status.can_become(outcome.status):
            raise IllegalRunTransitionException(
                f"A {self.status.value} run cannot become {outcome.status.value}"
            )
        return replace(
            self,
            status=outcome.status,
            output=outcome.output,
            error=outcome.error,
            lease_until=None,
            finished_at=at,
        )
