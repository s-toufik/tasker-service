from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum

from pycraftcore.scheduling import CronSchedule

from tasker_service.domain.constant.workflow_limits import MAX_DESCRIPTION_LENGTH, MAX_NAME_LENGTH
from tasker_service.domain.exception.illegal_workflow_transition_exception import (
    IllegalWorkflowTransitionException,
)
from tasker_service.domain.exception.invalid_workflow_exception import InvalidWorkflowException
from tasker_service.domain.model.card.card_graph import CardGraph
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.trigger_card import TriggerCard


class WorkflowState(StrEnum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    ARCHIVED = "ARCHIVED"


def checked_name(name: str) -> str:
    name = name.strip()
    if not 0 < len(name) <= MAX_NAME_LENGTH:
        raise InvalidWorkflowException(f"A name has 1 to {MAX_NAME_LENGTH} characters")
    return name


@dataclass(frozen=True, slots=True)
class Workflow:
    id: str
    owner: str
    name: str
    description: str
    graph: CardGraph
    state: WorkflowState
    version: int
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", checked_name(self.name))
        if len(self.description) > MAX_DESCRIPTION_LENGTH:
            raise InvalidWorkflowException(
                f"A description has at most {MAX_DESCRIPTION_LENGTH} characters"
            )
        if self.version < 1:
            raise InvalidWorkflowException("A workflow version starts at 1")

    @classmethod
    def created(
        cls, id: str, owner: str, name: str, description: str, graph: CardGraph, at: datetime
    ) -> Workflow:
        return cls(id, owner, name, description, graph, WorkflowState.ACTIVE, 1, at, at)

    def revised(self, name: str, description: str, graph: CardGraph, at: datetime) -> Workflow:
        if self.state is WorkflowState.ARCHIVED:
            raise IllegalWorkflowTransitionException("An archived workflow is read-only")
        return replace(
            self,
            name=name,
            description=description,
            graph=graph,
            version=self.version + 1,
            updated_at=at,
        )

    def paused(self, at: datetime) -> Workflow:
        return self._become(WorkflowState.PAUSED, (WorkflowState.ACTIVE,), at)

    def resumed(self, at: datetime) -> Workflow:
        return self._become(WorkflowState.ACTIVE, (WorkflowState.PAUSED,), at)

    def archived(self, at: datetime) -> Workflow:
        return self._become(
            WorkflowState.ARCHIVED, (WorkflowState.ACTIVE, WorkflowState.PAUSED), at
        )

    @property
    def trigger(self) -> TriggerCard | None:
        triggers = self.graph.of_kind(CardKind.TRIGGER)
        if len(triggers) != 1 or not isinstance(triggers[0], TriggerCard):
            return None
        return triggers[0]

    @property
    def schedule(self) -> CronSchedule | None:
        trigger = self.trigger
        return trigger.schedule() if trigger else None

    def _become(
        self, state: WorkflowState, allowed_from: tuple[WorkflowState, ...], at: datetime
    ) -> Workflow:
        if self.state not in allowed_from:
            raise IllegalWorkflowTransitionException(
                f"A {self.state.value} workflow cannot become {state.value}"
            )
        return replace(self, state=state, updated_at=at)
