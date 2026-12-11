import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from tasker_service.application.port.outbound.clock import Clock
from tasker_service.application.port.outbound.run_repository import RunRepository
from tasker_service.application.service.card_action_performer import CardActionPerformer
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card_graph import CardBody, CardGraph
from tasker_service.domain.model.card.card_path import CardPath
from tasker_service.domain.model.card.card_scope import CardScope, RunContext
from tasker_service.domain.model.card.card_work import Computed, RunEach, RunGroup, Work
from tasker_service.domain.model.run.run_step import RunStep
from tasker_service.domain.service.run_planner import Blocked, Fed, ReadyCard, RunPlanner, Settled


@dataclass(frozen=True, slots=True)
class GraphResult:
    outputs: Mapping[str, Any]
    failures: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Failed(Blocked):
    reason: str = ""


class CardGraphRunner:
    def __init__(
        self,
        planner: RunPlanner,
        performer: CardActionPerformer,
        steps: RunRepository,
        clock: Clock,
    ) -> None:
        self._planner = planner
        self._performer = performer
        self._steps = steps
        self._clock = clock

    async def run(
        self,
        run: RunContext,
        graph: CardGraph,
        seeds: Mapping[str, Any],
        parent: CardPath | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> GraphResult:
        settled: dict[str, Settled] = {}
        outputs: dict[str, Any] = {}
        failures: list[str] = []
        while not (wave := self._planner.wave(graph, seeds, settled)).done:
            for card in wave.skipped:
                settled[card.id] = Blocked()
                await self._steps.record(
                    RunStep.skipped(run.run_id, _path(parent, card.id), card, self._clock.now())
                )
            visible = {**(context or {}), **outputs}
            results = await asyncio.gather(
                *(
                    self._card(run, ready, _path(parent, ready.card.id), visible)
                    for ready in wave.ready
                )
            )
            for ready, result in zip(wave.ready, results, strict=True):
                settled[ready.card.id] = result
                if isinstance(result, Fed):
                    outputs[ready.card.id] = result.value
                else:
                    failures.append(result.reason)
        return GraphResult(outputs, tuple(failures))

    async def _card(
        self, run: RunContext, ready: ReadyCard, path: CardPath, context: Mapping[str, Any]
    ) -> Fed | Failed:
        step = RunStep.started(run.run_id, path, ready.card, self._clock.now())
        await self._steps.record(step)
        scope = CardScope(run, path, ready.input, context)
        try:
            result = await self._perform(ready.card.work(scope), scope)
        except asyncio.CancelledError:
            await asyncio.shield(self._steps.record(step.cancelled(self._clock.now())))
            raise
        except Exception as error:
            reason = str(error) or type(error).__name__
            await self._steps.record(step.failed(reason, self._clock.now()))
            return Failed(f"{ready.card.title} ({path}): {reason}")
        await self._steps.record(step.succeeded(result.value, self._clock.now()))
        return Fed(result.value, result.port)

    async def _perform(self, work: Work, scope: CardScope) -> Computed:
        match work:
            case RunGroup(body=body, input=value):
                return Computed(await self._body(scope, body, value, scope.path))
            case RunEach(body=body, items=items):
                return Computed(
                    [
                        await self._body(scope, body, item, scope.path.at(i))
                        for i, item in enumerate(items)
                    ]
                )
            case _:
                return await self._performer.perform(work)

    async def _body(self, scope: CardScope, body: CardBody, value: Any, path: CardPath) -> Any:
        result = await self.run(scope.run, body.graph, body.seeds(value), path, scope.context)
        if result.failures:
            raise CardFailureException("; ".join(result.failures))
        return body.output(result.outputs)


def _path(parent: CardPath | None, card_id: str) -> CardPath:
    return parent.inside(card_id) if parent else CardPath.root(card_id)
