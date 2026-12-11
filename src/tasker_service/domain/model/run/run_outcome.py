from dataclasses import dataclass
from typing import Any

from tasker_service.domain.model.run.run_status import RunStatus


@dataclass(frozen=True, slots=True)
class RunOutcome:
    status: RunStatus
    output: Any = None
    error: str | None = None

    def __post_init__(self) -> None:
        if not self.status.settled:
            raise ValueError("An outcome is a settled status")

    @classmethod
    def succeeded(cls, output: Any) -> RunOutcome:
        return cls(RunStatus.SUCCEEDED, output)

    @classmethod
    def failed(cls, error: str, output: Any = None) -> RunOutcome:
        return cls(RunStatus.FAILED, output, error)

    @classmethod
    def cancelled(cls, reason: str) -> RunOutcome:
        return cls(RunStatus.CANCELLED, None, reason)
