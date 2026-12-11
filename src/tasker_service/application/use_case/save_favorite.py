import uuid

from tasker_service.application.port.inbound.save_favorite_port import FavoriteDraft
from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.port.outbound.favorite_repository import FavoriteRepository
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.favorite.favorite_card import FavoriteCard
from tasker_service.domain.service.card_catalog import CardCatalog


class SaveFavorite:
    def __init__(self, favorites: FavoriteRepository, catalog: CardCatalog, clock: Clock) -> None:
        self._favorites = favorites
        self._catalog = catalog
        self._clock = clock

    async def handle(self, requester: Requester, draft: FavoriteDraft) -> FavoriteCard:
        card = self._catalog.config(dict(draft.config))
        favorite = FavoriteCard(
            str(uuid.uuid4()),
            requester.user,
            draft.name,
            card.document()["config"],
            self._clock.now(),
        )
        await self._favorites.add(favorite)
        return favorite
