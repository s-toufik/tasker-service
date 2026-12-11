from dataclasses import dataclass
from typing import Any, ClassVar, Self

from pycraftcore.templating import path_value

from tasker_service.domain.constant.card_limits import (
    DEFAULT_PORT,
    INPUT_PORT,
    MAX_FOR_EACH_ITEMS,
)
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_graph import CardBody, CardGraph
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import RunEach

DEFAULT_LOOP_NAME: str = "For each"


@dataclass(frozen=True, kw_only=True, slots=True)
class ForEachCard(Card):
    kind: ClassVar[CardKind] = CardKind.FOR_EACH
    name: str = DEFAULT_LOOP_NAME
    items: str = ""
    body: CardBody = CardBody(CardGraph())

    @classmethod
    def spec(cls) -> CardSpec:
        return CardSpec(
            CardKind.FOR_EACH,
            "For each",
            f"Runs its cards once per item of a list, in order (at most {MAX_FOR_EACH_ITEMS})",
            CardCategory.STRUCTURE,
            "orange",
            (INPUT_PORT,),
            (DEFAULT_PORT,),
            (
                FieldSpec("name", "Name", FieldType.TEXT, True, DEFAULT_LOOP_NAME),
                FieldSpec(
                    "items",
                    "Items",
                    FieldType.PATH,
                    help="path to a list in the input; empty: the input",
                ),
            ),
            container=True,
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(
            identity=identity,
            name=settings.text("name", DEFAULT_LOOP_NAME, 80).strip() or DEFAULT_LOOP_NAME,
            items=settings.text("items", "", 500).strip(),
            body=CardBody(
                settings.graph("cards", "connections"),
                settings.ids("inputIds"),
                settings.ids("outputIds"),
            ),
        )

    @property
    def title(self) -> str:
        return self.identity.label.strip() or self.name

    def settings(self) -> dict[str, Any]:
        return {"name": self.name, "items": self.items, **self.body.document()}

    def problems(self) -> tuple[str, ...]:
        return () if self.body.graph.cards else ("Put the cards to repeat inside",)

    def inner(self) -> CardBody:
        return self.body

    def work(self, scope: CardScope) -> RunEach:
        items = path_value(scope.input, self.items) if self.items else scope.input
        if not isinstance(items, list | tuple):
            raise CardFailureException(f"{self.items or 'the input'} is not a list")
        if len(items) > MAX_FOR_EACH_ITEMS:
            raise CardFailureException(
                f"{len(items)} items: a loop takes at most {MAX_FOR_EACH_ITEMS}"
            )
        return RunEach(self.body, tuple(items))
