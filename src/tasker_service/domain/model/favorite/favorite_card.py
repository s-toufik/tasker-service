from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from tasker_service.domain.model.workflow.workflow import checked_name


@dataclass(frozen=True, slots=True)
class FavoriteCard:
    id: str
    owner: str
    name: str
    config: Mapping[str, Any]
    created_at: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", checked_name(self.name))
