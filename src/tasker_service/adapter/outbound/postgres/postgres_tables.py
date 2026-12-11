import re
from dataclasses import dataclass

from tasker_service.adapter.constant.limits import TABLE_NAME_PATTERN


@dataclass(frozen=True, slots=True)
class PostgresTables:
    workflows: str
    schedules: str
    runs: str
    run_steps: str
    favorite_cards: str

    def __post_init__(self) -> None:
        for name in (
            self.workflows,
            self.schedules,
            self.runs,
            self.run_steps,
            self.favorite_cards,
        ):
            if not re.fullmatch(TABLE_NAME_PATTERN, name):
                raise ValueError(f"Not a table name: {name!r}")
