from typing import Protocol

from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.run.run_detail import RunDetail


class GetRunPort(Protocol):
    async def handle(self, requester: Requester, run_id: str) -> RunDetail: ...
