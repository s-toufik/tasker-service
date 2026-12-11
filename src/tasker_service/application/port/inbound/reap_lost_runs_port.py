from typing import Protocol


class ReapLostRunsPort(Protocol):
    async def handle(self) -> int: ...
