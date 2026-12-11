from dataclasses import dataclass, replace
from datetime import datetime

from pycraftcore.scheduling import CronSchedule


@dataclass(frozen=True, slots=True)
class WorkflowSchedule:
    workflow_id: str
    cron: CronSchedule
    next_run_at: datetime | None
    last_run_at: datetime | None = None

    @property
    def armed(self) -> bool:
        return self.next_run_at is not None

    def fired(self, at: datetime, next_run_at: datetime) -> WorkflowSchedule:
        return replace(self, last_run_at=at, next_run_at=next_run_at)

    def disarmed(self) -> WorkflowSchedule:
        return replace(self, next_run_at=None)
