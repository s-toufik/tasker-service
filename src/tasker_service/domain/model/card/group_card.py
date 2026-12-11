from dataclasses import dataclass
from typing import Any, ClassVar, Self

from tasker_service.domain.constant.card_limits import DEFAULT_PORT, INPUT_PORT
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_graph import CardBody, CardGraph
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import RunGroup

DEFAULT_GROUP_NAME: str = "Group"


@dataclass(frozen=True, kw_only=True, slots=True)
class GroupCard(Card):
    kind: ClassVar[CardKind] = CardKind.GROUP
    name: str = DEFAULT_GROUP_NAME
    body: CardBody = CardBody(CardGraph())

    @classmethod
    def spec(cls) -> CardSpec:
        return CardSpec(
            CardKind.GROUP,
            "Group",
            "Cards folded into one; open it to edit them",
            CardCategory.STRUCTURE,
            "gray",
            (INPUT_PORT,),
            (DEFAULT_PORT,),
            (FieldSpec("name", "Name", FieldType.TEXT, True, DEFAULT_GROUP_NAME),),
            creatable=False,
            container=True,
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(
            identity=identity,
            name=settings.text("name", DEFAULT_GROUP_NAME, 80).strip() or DEFAULT_GROUP_NAME,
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
        return {"name": self.name, **self.body.document()}

    def problems(self) -> tuple[str, ...]:
        return () if self.body.graph.cards else ("The group is empty",)

    def inner(self) -> CardBody:
        return self.body

    def work(self, scope: CardScope) -> RunGroup:
        return RunGroup(self.body, scope.input)
