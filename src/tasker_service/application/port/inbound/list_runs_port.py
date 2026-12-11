from dataclasses import dataclass
from typing import Protocol

from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.run.run_status import RunStatus
from tasker_service.domain.model.run.run_summary import RunSummary

MAX_PAGE_SIZE: int = 200
DEFAULT_PAGE_SIZE: int = 50


@dataclass(frozen=True, slots=True)
class RunQuery:
    owner: str | None = None
    workflow_id: str | None = None
    status: RunStatus | None = None
    limit: int = DEFAULT_PAGE_SIZE

    def __post_init__(self) -> None:
        if not 1 <= self.limit <= MAX_PAGE_SIZE:
            raise ValueError(f"limit is between 1 and {MAX_PAGE_SIZE}")


class ListRunsPort(Protocol):
    async def handle(self, requester: Requester, query: RunQuery) -> tuple[RunSummary, ...]: ...
