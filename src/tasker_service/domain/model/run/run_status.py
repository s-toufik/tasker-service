from enum import StrEnum


class RunStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

    @classmethod
    def active(cls) -> tuple[RunStatus, ...]:
        return tuple(status for status in cls if not status.settled)

    @property
    def settled(self) -> bool:
        return self in (RunStatus.SUCCEEDED, RunStatus.FAILED, RunStatus.CANCELLED)

    def can_become(self, status: RunStatus) -> bool:
        match self:
            case RunStatus.QUEUED:
                return status is not RunStatus.QUEUED
            case RunStatus.RUNNING:
                return status.settled
            case RunStatus.SUCCEEDED | RunStatus.FAILED | RunStatus.CANCELLED:
                return False
