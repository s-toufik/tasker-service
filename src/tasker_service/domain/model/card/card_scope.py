from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from tasker_service.domain.model.card.card_path import CardPath


@dataclass(frozen=True, slots=True)
class RunContext:
    run_id: str
    workflow_id: str | None
    owner: str
    trigger: str
    started_at: datetime


@dataclass(frozen=True, slots=True)
class CardScope:
    run: RunContext
    path: CardPath
    input: Any
    context: Mapping[str, Any]

    def templates(self) -> Mapping[str, Any]:
        return {**self.context, "input": self.input}
