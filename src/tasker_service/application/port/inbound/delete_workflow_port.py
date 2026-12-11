from typing import Protocol

from tasker_service.domain.model.access.requester import Requester


class DeleteWorkflowPort(Protocol):
    async def handle(self, requester: Requester, workflow_id: str) -> None: ...
