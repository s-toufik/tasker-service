from tasker_service.application.port.outbound.favorite_repository import FavoriteRepository
from tasker_service.domain.exception.favorite_not_found_exception import FavoriteNotFoundException
from tasker_service.domain.model.access.requester import Requester


class DeleteFavorite:
    def __init__(self, favorites: FavoriteRepository) -> None:
        self._favorites = favorites

    async def handle(self, requester: Requester, favorite_id: str) -> None:
        favorite = await self._favorites.find(favorite_id)
        if favorite is None or favorite.owner != requester.user:
            raise FavoriteNotFoundException(f"No favorite {favorite_id}")
        await self._favorites.delete(favorite_id)
