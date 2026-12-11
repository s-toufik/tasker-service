from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.port.outbound.run_repository import RunRepository
from tasker_service.application.service.execution_settings import ExecutionSettings


class PurgeOldRuns:
    def __init__(self, runs: RunRepository, clock: Clock, settings: ExecutionSettings) -> None:
        self._runs = runs
        self._clock = clock
        self._settings = settings

    async def handle(self) -> int:
        return await self._runs.purge(self._clock.now() - self._settings.run_retention)
