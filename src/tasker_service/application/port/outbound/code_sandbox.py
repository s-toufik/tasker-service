from typing import Any, Protocol

from tasker_service.domain.model.card.card_work import CodeExecution


class CodeSandbox(Protocol):
    async def execute(self, execution: CodeExecution) -> Any: ...
