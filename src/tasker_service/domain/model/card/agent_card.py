import uuid
from dataclasses import dataclass
from typing import Any, ClassVar, Self

from pycraftcore.templating import resolve

from tasker_service.domain.constant.card_limits import (
    AGENT_CONTEXT_NAMESPACE,
    AGENTS,
    DEFAULT_PORT,
    INPUT_PORT,
)
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import AgentQuestion


@dataclass(frozen=True, kw_only=True, slots=True)
class AgentCard(Card):
    kind: ClassVar[CardKind] = CardKind.AGENT
    agent: str = ""
    prompt: str = ""
    auto_approve: bool = False

    @classmethod
    def spec(cls) -> CardSpec:
        return CardSpec(
            CardKind.AGENT,
            "Agent",
            "Asks an agent and passes on its answer",
            CardCategory.CALL,
            "indigo",
            (INPUT_PORT,),
            (DEFAULT_PORT,),
            (
                FieldSpec("agent", "Agent", FieldType.CHOICE, True, choices_from=AGENTS),
                FieldSpec("prompt", "Prompt", FieldType.LONG_TEMPLATE, True),
                FieldSpec(
                    "autoApprove", "Run its plan without asking", FieldType.BOOLEAN, default=False
                ),
            ),
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(
            identity=identity,
            agent=settings.text("agent", "", 100).strip(),
            prompt=settings.text("prompt"),
            auto_approve=settings.flag("autoApprove"),
        )

    def settings(self) -> dict[str, Any]:
        return {"agent": self.agent, "prompt": self.prompt, "autoApprove": self.auto_approve}

    def work(self, scope: CardScope) -> AgentQuestion:
        prompt = resolve(self.prompt, scope.templates()).strip()
        if not prompt:
            raise CardFailureException("The prompt is empty once filled in")
        context_id = uuid.uuid5(AGENT_CONTEXT_NAMESPACE, f"{scope.run.run_id}:{scope.path}")
        return AgentQuestion(self.agent, prompt, str(context_id), self.auto_approve)
