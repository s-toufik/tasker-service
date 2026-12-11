from dataclasses import dataclass
from typing import Any, ClassVar, Self

from tasker_service.domain.constant.card_limits import (
    CODE_DEFAULT_TIMEOUT,
    CODE_MAX_TIMEOUT,
    CODE_MIN_TIMEOUT,
    DEFAULT_PORT,
    INPUT_PORT,
    MAX_SCRIPT_LENGTH,
)
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import CodeExecution

DEFAULT_SCRIPT: str = "result = input"


@dataclass(frozen=True, kw_only=True, slots=True)
class CodeCard(Card):
    kind: ClassVar[CardKind] = CardKind.CODE
    script: str = DEFAULT_SCRIPT
    timeout_seconds: int = CODE_DEFAULT_TIMEOUT

    @classmethod
    def spec(cls) -> CardSpec:
        return CardSpec(
            CardKind.CODE,
            "Code",
            "Runs Python in the sandbox: read input, set result",
            CardCategory.DATA,
            "violet",
            (INPUT_PORT,),
            (DEFAULT_PORT,),
            (
                FieldSpec("script", "Script", FieldType.CODE, True, DEFAULT_SCRIPT),
                FieldSpec(
                    "timeoutSeconds",
                    "Timeout (s)",
                    FieldType.NUMBER,
                    True,
                    CODE_DEFAULT_TIMEOUT,
                    minimum=CODE_MIN_TIMEOUT,
                    maximum=CODE_MAX_TIMEOUT,
                ),
            ),
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(
            identity=identity,
            script=settings.text("script", DEFAULT_SCRIPT, MAX_SCRIPT_LENGTH),
            timeout_seconds=settings.number("timeoutSeconds", CODE_DEFAULT_TIMEOUT),
        )

    def settings(self) -> dict[str, Any]:
        return {"script": self.script, "timeoutSeconds": self.timeout_seconds}

    def work(self, scope: CardScope) -> CodeExecution:
        return CodeExecution(self.script, scope.input, self.timeout_seconds)
