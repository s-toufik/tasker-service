from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from tasker_service.domain.model.favorite.favorite_card import FavoriteCard


class FavoriteDraftSchema(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    config: dict[str, Any]


class FavoriteSchema(BaseModel):
    id: str
    name: str
    config: dict[str, Any]
    created_at: datetime

    @classmethod
    def from_domain(cls, favorite: FavoriteCard) -> FavoriteSchema:
        return cls(
            id=favorite.id,
            name=favorite.name,
            config=dict(favorite.config),
            created_at=favorite.created_at,
        )


class FavoriteListSchema(BaseModel):
    favorites: list[FavoriteSchema]

    @classmethod
    def from_domain(cls, favorites: tuple[FavoriteCard, ...]) -> FavoriteListSchema:
        return cls(favorites=[FavoriteSchema.from_domain(favorite) for favorite in favorites])
