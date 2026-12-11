from typing import Protocol

from tasker_service.domain.model.card.card_work import AgentQuestion


class AgentGateway(Protocol):
    async def ask(self, question: AgentQuestion) -> str: ...
