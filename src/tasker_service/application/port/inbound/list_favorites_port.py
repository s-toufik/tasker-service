from typing import Protocol

from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.favorite.favorite_card import FavoriteCard


class ListFavoritesPort(Protocol):
    async def handle(self, requester: Requester) -> tuple[FavoriteCard, ...]: ...
