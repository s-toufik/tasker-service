from tasker_service.application.port.outbound.owner_directory import OwnerDirectory
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.owner.owner_summary import OwnerSummary
from tasker_service.domain.service.access_policy import AccessPolicy


class ListOwners:
    def __init__(self, owners: OwnerDirectory, policy: AccessPolicy) -> None:
        self._owners = owners
        self._policy = policy

    async def handle(self, requester: Requester) -> tuple[OwnerSummary, ...]:
        self._policy.ensure_admin(requester)
        return await self._owners.owners()
