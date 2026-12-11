from dataclasses import dataclass
from typing import Any, Protocol

from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.run.run import Run


@dataclass(frozen=True, slots=True)
class DraftRun:
    name: str
    cards: list[Any]
    connections: list[Any]


class RunDraftPort(Protocol):
    async def handle(self, requester: Requester, draft: DraftRun) -> Run: ...
