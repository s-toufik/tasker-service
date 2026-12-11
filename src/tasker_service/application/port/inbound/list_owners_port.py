from typing import Protocol

from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.owner.owner_summary import OwnerSummary


class ListOwnersPort(Protocol):
    async def handle(self, requester: Requester) -> tuple[OwnerSummary, ...]: ...
