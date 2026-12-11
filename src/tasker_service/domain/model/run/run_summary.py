from dataclasses import dataclass
from datetime import datetime

from tasker_service.domain.model.run.run_status import RunStatus
from tasker_service.domain.model.run.run_trigger import RunTrigger


@dataclass(frozen=True, slots=True)
class RunSummary:
    id: str
    workflow_id: str | None
    workflow_version: int | None
    name: str
    owner: str
    trigger: RunTrigger
    status: RunStatus
    error: str | None
    requested_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
