from typing import Protocol


class StartDueRunsPort(Protocol):
    async def handle(self) -> int: ...
