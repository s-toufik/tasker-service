from dataclasses import dataclass
from typing import Any, ClassVar, Self

from pycraftcore.templating import path_value

from tasker_service.domain.constant.card_limits import DEFAULT_OUTPUT_NAME, INPUT_PORT
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import Computed


@dataclass(frozen=True, kw_only=True, slots=True)
class OutputCard(Card):
    kind: ClassVar[CardKind] = CardKind.OUTPUT
    name: str = DEFAULT_OUTPUT_NAME
    path: str = ""

    @classmethod
    def spec(cls) -> CardSpec:
        return CardSpec(
            CardKind.OUTPUT,
            "Output",
            "Names a value as the run's result",
            CardCategory.DATA,
            "emerald",
            (INPUT_PORT,),
            (),
            (
                FieldSpec("name", "Name", FieldType.TEXT, True, DEFAULT_OUTPUT_NAME),
                FieldSpec("path", "Path", FieldType.PATH, help="in the input; empty: the input"),
            ),
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(
            identity=identity,
            name=settings.text("name", DEFAULT_OUTPUT_NAME, 80).strip() or DEFAULT_OUTPUT_NAME,
            path=settings.text("path", "", 500).strip(),
        )

    def settings(self) -> dict[str, Any]:
        return {"name": self.name, "path": self.path}

    def work(self, scope: CardScope) -> Computed:
        return Computed(path_value(scope.input, self.path) if self.path else scope.input)
