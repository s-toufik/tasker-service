from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True, slots=True)
class ExecutionSettings:
    worker: str
    run_timeout: timedelta = timedelta(minutes=30)
    cancel_poll: timedelta = timedelta(seconds=1)
    lease_renewal: timedelta = timedelta(seconds=10)
    run_retention: timedelta = timedelta(days=30)

    def __post_init__(self) -> None:
        if not self.worker.strip():
            raise ValueError("A worker needs a name")
        if min(
            self.run_timeout, self.cancel_poll, self.lease_renewal, self.run_retention
        ) <= timedelta(0):
            raise ValueError("Execution intervals are positive")
