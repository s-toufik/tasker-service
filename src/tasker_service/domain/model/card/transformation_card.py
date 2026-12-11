from dataclasses import dataclass
from typing import Any, ClassVar, Self

from pycraftcore.templating import path_value

from tasker_service.domain.constant.card_limits import DEFAULT_PORT, INPUT_PORT
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import Computed


@dataclass(frozen=True, kw_only=True, slots=True)
class TransformationCard(Card):
    kind: ClassVar[CardKind] = CardKind.TRANSFORM
    mappings: tuple[tuple[str, str], ...] = ()

    @classmethod
    def spec(cls) -> CardSpec:
        return CardSpec(
            CardKind.TRANSFORM,
            "Transform",
            "Builds a new object from paths in its input",
            CardCategory.DATA,
            "teal",
            (INPUT_PORT,),
            (DEFAULT_PORT,),
            (
                FieldSpec(
                    "mappings",
                    "Fields",
                    FieldType.PAIRS,
                    pair=("to", "from"),
                    help="name ◄ path in the input, e.g. total ◄ body.count",
                ),
            ),
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(identity=identity, mappings=settings.pairs("mappings", "to", "from"))

    def settings(self) -> dict[str, Any]:
        return {"mappings": [{"to": target, "from": source} for target, source in self.mappings]}

    def problems(self) -> tuple[str, ...]:
        return () if self.mappings else ("Add at least one field",)

    def work(self, scope: CardScope) -> Computed:
        return Computed(
            {target: path_value(scope.input, source) for target, source in self.mappings}
        )
