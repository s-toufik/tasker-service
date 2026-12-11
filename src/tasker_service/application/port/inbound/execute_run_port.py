from typing import Protocol


class ExecuteRunPort(Protocol):
    async def handle(self) -> bool: ...
