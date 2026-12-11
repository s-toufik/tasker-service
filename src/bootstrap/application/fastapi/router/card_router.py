from collections.abc import Callable

from fastapi import APIRouter

from bootstrap.application.fastapi.router.gateway_identity import CurrentRequester
from bootstrap.application.fastapi.schema.card_schema import CardCatalogSchema
from tasker_service.application.port.inbound.list_cards_port import ListCardsPort

CARD_TAG: str = "Card"
CARDS_PATH: str = "/v1/cards"


def card_router(cards: Callable[[], ListCardsPort]) -> APIRouter:
    router = APIRouter(prefix=CARDS_PATH, tags=[CARD_TAG])

    @router.get("")
    async def list_cards(requester: CurrentRequester) -> CardCatalogSchema:
        return CardCatalogSchema.from_domain(await cards().handle())

    return router
