from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, Self

from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardSpec
from tasker_service.domain.model.card.card_work import Work

if TYPE_CHECKING:
    from tasker_service.domain.model.card.card_graph import CardBody


@dataclass(frozen=True, kw_only=True, slots=True)
class Card(ABC):
    kind: ClassVar[CardKind]
    identity: CardIdentity

    @property
    def id(self) -> str:
        return self.identity.id

    @property
    def title(self) -> str:
        return self.identity.label.strip() or self.spec().label

    @classmethod
    @abstractmethod
    def spec(cls) -> CardSpec: ...

    @classmethod
    @abstractmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self: ...

    @abstractmethod
    def settings(self) -> dict[str, Any]: ...

    @abstractmethod
    def work(self, scope: CardScope) -> Work: ...

    def problems(self) -> tuple[str, ...]:
        return ()

    def inner(self) -> CardBody | None:
        return None

    def document(self) -> dict[str, Any]:
        document: dict[str, Any] = {
            "id": self.identity.id,
            "x": self.identity.position.x,
            "y": self.identity.position.y,
            "config": {"kind": self.kind.value, **self.settings()},
        }
        if self.identity.label:
            document["label"] = self.identity.label
        return document
