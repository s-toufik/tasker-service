from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from typing import Any

from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_path import CardPath


class StepStatus(StrEnum):
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    CANCELLED = "CANCELLED"


@dataclass(frozen=True, slots=True)
class RunStep:
    run_id: str
    card_path: str
    kind: str
    label: str
    status: StepStatus
    started_at: datetime
    output: Any = None
    error: str | None = None
    finished_at: datetime | None = None

    @classmethod
    def started(cls, run_id: str, path: CardPath, card: Card, at: datetime) -> RunStep:
        return cls(run_id, str(path), card.kind.value, card.title, StepStatus.RUNNING, at)

    @classmethod
    def skipped(cls, run_id: str, path: CardPath, card: Card, at: datetime) -> RunStep:
        return cls(
            run_id, str(path), card.kind.value, card.title, StepStatus.SKIPPED, at, None, None, at
        )

    def succeeded(self, output: Any, at: datetime) -> RunStep:
        return replace(self, status=StepStatus.SUCCEEDED, output=output, finished_at=at)

    def failed(self, error: str, at: datetime) -> RunStep:
        return replace(self, status=StepStatus.FAILED, error=error, finished_at=at)

    def cancelled(self, at: datetime) -> RunStep:
        return replace(self, status=StepStatus.CANCELLED, finished_at=at)
