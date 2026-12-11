from dataclasses import dataclass
from typing import Any, Protocol

from tasker_service.application.service.saved_workflow import SavedWorkflow
from tasker_service.domain.model.access.requester import Requester


@dataclass(frozen=True, slots=True)
class WorkflowDraft:
    id: str
    name: str
    description: str
    cards: list[Any]
    connections: list[Any]


class SaveWorkflowPort(Protocol):
    async def handle(self, requester: Requester, draft: WorkflowDraft) -> SavedWorkflow: ...
