from typing import Protocol

from tasker_service.domain.model.owner.owner_summary import OwnerSummary


class OwnerDirectory(Protocol):
    async def owners(self) -> tuple[OwnerSummary, ...]: ...
