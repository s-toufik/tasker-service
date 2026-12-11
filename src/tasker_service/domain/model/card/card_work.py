from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from tasker_service.domain.constant.card_limits import DEFAULT_PORT
from tasker_service.domain.exception.card_failure_exception import CardFailureException

if TYPE_CHECKING:
    from tasker_service.domain.model.card.card_graph import CardBody

FAILURE_STATUS: int = 400


@dataclass(frozen=True, slots=True)
class Work: ...


@dataclass(frozen=True, slots=True)
class Computed(Work):
    value: Any
    port: str = DEFAULT_PORT


@dataclass(frozen=True, slots=True)
class HttpAnswer:
    status: int
    body: Any


@dataclass(frozen=True, slots=True)
class HttpRequest(Work):
    method: str
    url: str
    headers: tuple[tuple[str, str], ...]
    body: str | None
    timeout: int

    def outcome(self, answer: HttpAnswer) -> Computed:
        if answer.status >= FAILURE_STATUS:
            raise CardFailureException(f"{self.method} {self.url} answered {answer.status}")
        return Computed({"status": answer.status, "body": answer.body})


@dataclass(frozen=True, slots=True)
class CodeExecution(Work):
    script: str
    input: Any
    timeout: int

    def outcome(self, result: Any) -> Computed:
        return Computed(result)


@dataclass(frozen=True, slots=True)
class AgentQuestion(Work):
    agent: str
    prompt: str
    context_id: str
    auto_approve: bool

    def outcome(self, answer: str) -> Computed:
        return Computed(answer)


@dataclass(frozen=True, slots=True)
class NotificationRequest(Work):
    id: str
    channel: str
    to: str | None
    subject: str
    body: str
    format: str
    owner: str
    correlation: Mapping[str, str] = field(default_factory=dict)

    def outcome(self) -> Computed:
        return Computed({"notificationId": self.id})


@dataclass(frozen=True, slots=True)
class Wait(Work):
    seconds: int
    value: Any

    def outcome(self) -> Computed:
        return Computed(self.value)


@dataclass(frozen=True, slots=True)
class RunGroup(Work):
    body: CardBody
    input: Any


@dataclass(frozen=True, slots=True)
class RunEach(Work):
    body: CardBody
    items: tuple[Any, ...]
