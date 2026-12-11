from typing import Protocol

from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.run.run import Run


class RunWorkflowPort(Protocol):
    async def handle(self, requester: Requester, workflow_id: str) -> Run: ...
