import json
from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from typing import Any


class RecordingRepository:
    def __init__(self, *answers: Sequence[Mapping[str, Any]]) -> None:
        self.statements: list[tuple[str, tuple[Any, ...]]] = []
        self.transactions = 0
        self._answers = list(answers)

    async def execute(self, query: str, parameters: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        self.statements.append((" ".join(query.split()), parameters))
        return [dict(row) for row in self._answers.pop(0)] if self._answers else []

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[RecordingRepository]:
        self.transactions += 1
        yield self


def loaded(value: Any) -> Any:
    return json.loads(value) if isinstance(value, str) else value
