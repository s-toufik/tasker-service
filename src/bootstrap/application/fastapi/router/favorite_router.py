import uuid
from collections.abc import Callable

from fastapi import APIRouter, status

from bootstrap.application.fastapi.router.gateway_identity import CurrentRequester
from bootstrap.application.fastapi.schema.favorite_schema import (
    FavoriteDraftSchema,
    FavoriteListSchema,
    FavoriteSchema,
)
from tasker_service.application.port.inbound.delete_favorite_port import DeleteFavoritePort
from tasker_service.application.port.inbound.list_favorites_port import ListFavoritesPort
from tasker_service.application.port.inbound.save_favorite_port import (
    FavoriteDraft,
    SaveFavoritePort,
)

FAVORITE_TAG: str = "Favorite"
FAVORITES_PATH: str = "/v1/favorites"
FAVORITE_PATH: str = "/{favorite_id}"


def favorite_router(
    favorites: Callable[[], ListFavoritesPort],
    save: Callable[[], SaveFavoritePort],
    delete: Callable[[], DeleteFavoritePort],
) -> APIRouter:
    router = APIRouter(prefix=FAVORITES_PATH, tags=[FAVORITE_TAG])

    @router.get("")
    async def list_all(requester: CurrentRequester) -> FavoriteListSchema:
        return FavoriteListSchema.from_domain(await favorites().handle(requester))

    @router.post("", status_code=status.HTTP_201_CREATED)
    async def save_one(requester: CurrentRequester, draft: FavoriteDraftSchema) -> FavoriteSchema:
        favorite = await save().handle(requester, FavoriteDraft(draft.name, draft.config))
        return FavoriteSchema.from_domain(favorite)

    @router.delete(FAVORITE_PATH, status_code=status.HTTP_204_NO_CONTENT)
    async def delete_one(requester: CurrentRequester, favorite_id: uuid.UUID) -> None:
        await delete().handle(requester, str(favorite_id))

    return router
