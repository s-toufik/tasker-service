from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class OwnerSummary:
    owner: str
    workflows: int
    runs: int
    active_runs: int
    last_run_at: datetime | None
