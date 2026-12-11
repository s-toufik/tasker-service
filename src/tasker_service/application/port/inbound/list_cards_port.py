from typing import Protocol

from tasker_service.domain.model.card.card_spec import CardSpec


class ListCardsPort(Protocol):
    async def handle(self) -> tuple[CardSpec, ...]: ...
