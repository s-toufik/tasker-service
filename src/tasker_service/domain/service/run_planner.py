from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_graph import CardGraph


@dataclass(frozen=True, slots=True)
class Fed:
    value: Any
    port: str


@dataclass(frozen=True, slots=True)
class Blocked: ...


type Settled = Fed | Blocked


@dataclass(frozen=True, slots=True)
class ReadyCard:
    card: Card
    input: Any


@dataclass(frozen=True, slots=True)
class Wave:
    ready: tuple[ReadyCard, ...] = ()
    skipped: tuple[Card, ...] = ()

    @property
    def done(self) -> bool:
        return not self.ready and not self.skipped


class RunPlanner:
    def wave(
        self, graph: CardGraph, seeds: Mapping[str, Any], settled: Mapping[str, Settled]
    ) -> Wave:
        dag = graph.dag
        ready: list[ReadyCard] = []
        skipped: list[Card] = []
        for card in graph.cards:
            if card.id in settled:
                continue
            if card.id in seeds:
                ready.append(ReadyCard(card, seeds[card.id]))
                continue
            incoming = dag.incoming(card.id)
            if any(edge.source not in settled for edge in incoming):
                continue
            fed = {
                edge.source: result.value
                for edge in incoming
                if isinstance(result := settled[edge.source], Fed) and result.port == edge.port
            }
            if not fed:
                skipped.append(card)
            else:
                value = next(iter(fed.values())) if len(fed) == 1 else fed
                ready.append(ReadyCard(card, value))
        return Wave(tuple(ready), tuple(skipped))
