from typing import Protocol


class PurgeOldRunsPort(Protocol):
    async def handle(self) -> int: ...
