from collections.abc import Mapping
from typing import Any

from pycraftcore.repository.port import AsyncRepository

from tasker_service.adapter.outbound.postgres.json_column import json_text
from tasker_service.adapter.outbound.postgres.postgres_tables import PostgresTables
from tasker_service.domain.model.favorite.favorite_card import FavoriteCard

FAVORITE_COLUMNS: str = "id, owner, name, config, created_at"


class PostgresFavoriteRepository:
    def __init__(self, repository: AsyncRepository, tables: PostgresTables) -> None:
        self._repository = repository
        self._table = tables.favorite_cards

    async def of_owner(self, owner: str) -> tuple[FavoriteCard, ...]:
        rows = await self._repository.execute(
            f"SELECT {FAVORITE_COLUMNS} FROM {self._table} WHERE owner = %s ORDER BY created_at",
            (owner,),
        )
        return tuple(_favorite(row) for row in rows)

    async def find(self, favorite_id: str) -> FavoriteCard | None:
        rows = await self._repository.execute(
            f"SELECT {FAVORITE_COLUMNS} FROM {self._table} WHERE id = %s", (favorite_id,)
        )
        return _favorite(rows[0]) if rows else None

    async def add(self, favorite: FavoriteCard) -> None:
        await self._repository.execute(
            f"INSERT INTO {self._table} ({FAVORITE_COLUMNS}) VALUES (%s, %s, %s, %s::jsonb, %s)",
            (
                favorite.id,
                favorite.owner,
                favorite.name,
                json_text(dict(favorite.config)),
                favorite.created_at,
            ),
        )

    async def delete(self, favorite_id: str) -> None:
        await self._repository.execute(f"DELETE FROM {self._table} WHERE id = %s", (favorite_id,))


def _favorite(row: Mapping[str, Any]) -> FavoriteCard:
    return FavoriteCard(
        str(row["id"]),
        row["owner"],
        row["name"],
        dict(row["config"]),
        row["created_at"],
    )
