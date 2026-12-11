import asyncio
from contextlib import suppress

from pycraftcore.work_queue import WorkQueue

from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.port.outbound.run_repository import RunRepository
from tasker_service.application.port.outbound.sleeper import Sleeper
from tasker_service.application.service.card_graph_runner import CardGraphRunner
from tasker_service.application.service.execution_settings import ExecutionSettings
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.output_card import OutputCard
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_outcome import RunOutcome
from tasker_service.domain.model.run.run_status import RunStatus


class ExecuteRun:
    def __init__(
        self,
        queue: WorkQueue,
        runs: RunRepository,
        runner: CardGraphRunner,
        sleeper: Sleeper,
        clock: Clock,
        settings: ExecutionSettings,
    ) -> None:
        self._queue = queue
        self._runs = runs
        self._runner = runner
        self._sleeper = sleeper
        self._clock = clock
        self._settings = settings

    async def handle(self) -> bool:
        run_id = await self._queue.claim(self._settings.worker)
        if run_id is None:
            return False
        run = await self._runs.find(run_id)
        if run is None:
            return True
        outcome = await self._outcome(run)
        await self._runs.settle(run.finished(outcome, self._clock.now()), RunStatus.RUNNING)
        return True

    async def _outcome(self, run: Run) -> RunOutcome:
        walk = asyncio.create_task(self._walk(run))
        watch = asyncio.create_task(self._watch(run))
        try:
            done, _ = await asyncio.wait(
                {walk, watch},
                timeout=self._settings.run_timeout.total_seconds(),
                return_when=asyncio.FIRST_COMPLETED,
            )
        finally:
            for task in (walk, watch):
                if not task.done():
                    task.cancel()
                    with suppress(asyncio.CancelledError):
                        await task
        if walk in done:
            return walk.result()
        if watch in done:
            return watch.result()
        return RunOutcome.failed(f"The run took longer than {self._settings.run_timeout}")

    async def _walk(self, run: Run) -> RunOutcome:
        graph = run.snapshot
        seeds = {card.id: None for card in graph.of_kind(CardKind.TRIGGER)}
        result = await self._runner.run(run.context(), graph, seeds)
        output = {
            card.name: result.outputs[card.id]
            for card in graph.cards
            if isinstance(card, OutputCard) and card.id in result.outputs
        } or None
        if result.failures:
            return RunOutcome.failed("; ".join(result.failures), output)
        return RunOutcome.succeeded(output)

    async def _watch(self, run: Run) -> RunOutcome:
        polls_per_renewal = max(1, round(self._settings.lease_renewal / self._settings.cancel_poll))
        polls = 0
        while True:
            await self._sleeper.sleep(self._settings.cancel_poll.total_seconds())
            polls += 1
            if await self._runs.cancel_requested(run.id):
                return RunOutcome.cancelled("Cancelled while it ran")
            if polls % polls_per_renewal == 0 and not await self._queue.renew(
                self._settings.worker, run.id
            ):
                return RunOutcome.failed("The run lost its lease to the reaper")
