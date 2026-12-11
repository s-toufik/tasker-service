from pycraftcore.work_queue import WorkQueue

from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.port.outbound.run_repository import RunRepository
from tasker_service.domain.model.run.run_outcome import RunOutcome
from tasker_service.domain.model.run.run_status import RunStatus

REAP_BATCH: int = 50
LOST_RUN: str = "The worker running it stopped answering; a run is never started twice"


class ReapLostRuns:
    def __init__(self, queue: WorkQueue, runs: RunRepository, clock: Clock) -> None:
        self._queue = queue
        self._runs = runs
        self._clock = clock

    async def handle(self) -> int:
        reaped = 0
        for run_id in await self._queue.expired(REAP_BATCH):
            run = await self._runs.find(run_id)
            if run is None or run.status is not RunStatus.RUNNING:
                continue
            failed = run.finished(RunOutcome.failed(LOST_RUN), self._clock.now())
            if await self._runs.settle(failed, RunStatus.RUNNING):
                reaped += 1
        return reaped
