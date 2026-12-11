from typing import Protocol

from tasker_service.application.service.saved_workflow import SavedWorkflow
from tasker_service.domain.model.access.requester import Requester


class ResumeWorkflowPort(Protocol):
    async def handle(self, requester: Requester, workflow_id: str) -> SavedWorkflow: ...
