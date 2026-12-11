from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.favorite.favorite_card import FavoriteCard


@dataclass(frozen=True, slots=True)
class FavoriteDraft:
    name: str
    config: Mapping[str, Any]


class SaveFavoritePort(Protocol):
    async def handle(self, requester: Requester, draft: FavoriteDraft) -> FavoriteCard: ...
