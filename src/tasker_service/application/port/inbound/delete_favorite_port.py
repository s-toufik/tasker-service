from typing import Protocol

from tasker_service.domain.model.access.requester import Requester


class DeleteFavoritePort(Protocol):
    async def handle(self, requester: Requester, favorite_id: str) -> None: ...
