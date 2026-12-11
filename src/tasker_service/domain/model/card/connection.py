from dataclasses import dataclass

from tasker_service.domain.constant.card_limits import DEFAULT_PORT
from tasker_service.domain.exception.invalid_workflow_exception import InvalidWorkflowException


@dataclass(frozen=True, slots=True)
class Connection:
    id: str
    from_id: str
    to_id: str
    from_port: str = DEFAULT_PORT

    def __post_init__(self) -> None:
        if not self.id or not self.from_id or not self.to_id or not self.from_port:
            raise InvalidWorkflowException("A connection joins two cards through a port")
        if self.from_id == self.to_id:
            raise InvalidWorkflowException(f"Connection {self.id} joins a card to itself")

    def document(self) -> dict[str, str]:
        return {
            "id": self.id,
            "fromId": self.from_id,
            "toId": self.to_id,
            "fromPort": self.from_port,
        }
