from tasker_service.domain.model.card.card_spec import CardSpec
from tasker_service.domain.service.card_catalog import CardCatalog


class ListCards:
    def __init__(self, catalog: CardCatalog) -> None:
        self._catalog = catalog

    async def handle(self) -> tuple[CardSpec, ...]:
        return self._catalog.specs()
