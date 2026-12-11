from dataclasses import dataclass
from datetime import datetime

from tasker_service.domain.model.workflow.workflow import WorkflowState


@dataclass(frozen=True, slots=True)
class WorkflowSummary:
    id: str
    owner: str
    name: str
    description: str
    state: WorkflowState
    version: int
    updated_at: datetime
    next_run_at: datetime | None
    last_run_at: datetime | None
