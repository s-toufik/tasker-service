from dataclasses import dataclass
from typing import Any, ClassVar, Self

from tasker_service.domain.constant.card_limits import (
    DEFAULT_PORT,
    DELAY_MAX_SECONDS,
    DELAY_MIN_SECONDS,
    INPUT_PORT,
)
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import Wait

DEFAULT_DELAY: int = 60


@dataclass(frozen=True, kw_only=True, slots=True)
class DelayCard(Card):
    kind: ClassVar[CardKind] = CardKind.DELAY
    seconds: int = DEFAULT_DELAY

    @classmethod
    def spec(cls) -> CardSpec:
        return CardSpec(
            CardKind.DELAY,
            "Delay",
            "Waits, then passes its input on",
            CardCategory.LOGIC,
            "slate",
            (INPUT_PORT,),
            (DEFAULT_PORT,),
            (
                FieldSpec(
                    "seconds",
                    "Seconds",
                    FieldType.NUMBER,
                    True,
                    DEFAULT_DELAY,
                    minimum=DELAY_MIN_SECONDS,
                    maximum=DELAY_MAX_SECONDS,
                ),
            ),
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(identity=identity, seconds=settings.number("seconds", DEFAULT_DELAY))

    def settings(self) -> dict[str, Any]:
        return {"seconds": self.seconds}

    def work(self, scope: CardScope) -> Wait:
        return Wait(self.seconds, scope.input)
