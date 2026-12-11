from tasker_service.application.port.outbound.favorite_repository import FavoriteRepository
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.favorite.favorite_card import FavoriteCard


class ListFavorites:
    def __init__(self, favorites: FavoriteRepository) -> None:
        self._favorites = favorites

    async def handle(self, requester: Requester) -> tuple[FavoriteCard, ...]:
        return await self._favorites.of_owner(requester.user)
