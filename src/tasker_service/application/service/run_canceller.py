from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.port.outbound.run_repository import RunRepository
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_status import RunStatus


class RunCanceller:
    def __init__(self, runs: RunRepository, clock: Clock) -> None:
        self._runs = runs
        self._clock = clock

    async def cancel(self, run: Run) -> Run:
        asked = run.cancel_requested(self._clock.now())
        if asked.status.settled:
            if await self._runs.settle(asked, RunStatus.QUEUED):
                return asked
            current = await self._runs.find(run.id)
            if current is None or current.status.settled:
                return current or asked
            asked = current.cancel_requested(self._clock.now())
        await self._runs.request_cancel(asked)
        return asked

    async def cancel_all(self, workflow_id: str) -> tuple[Run, ...]:
        return tuple([await self.cancel(run) for run in await self._runs.active(workflow_id)])
