from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from pycraftcore.dag import Dag, Edge

from tasker_service.domain.constant.card_limits import MAX_CARDS
from tasker_service.domain.exception.invalid_workflow_exception import InvalidWorkflowException
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_path import CardPath
from tasker_service.domain.model.card.connection import Connection


@dataclass(frozen=True, slots=True)
class CardGraph:
    cards: tuple[Card, ...] = ()
    connections: tuple[Connection, ...] = ()

    def __post_init__(self) -> None:
        ids = [card.id for card in self.cards]
        if len(set(ids)) != len(ids):
            raise InvalidWorkflowException("A card id appears twice")
        known = set(ids)
        for connection in self.connections:
            if connection.from_id not in known or connection.to_id not in known:
                raise InvalidWorkflowException(f"Connection {connection.id} joins unknown cards")
        if sum(1 for _ in self.walk()) > MAX_CARDS:
            raise InvalidWorkflowException(f"A workflow has at most {MAX_CARDS} cards")

    def card(self, card_id: str) -> Card:
        for card in self.cards:
            if card.id == card_id:
                return card
        raise KeyError(card_id)

    def of_kind(self, kind: CardKind) -> tuple[Card, ...]:
        return tuple(card for card in self.cards if card.kind is kind)

    @property
    def dag(self) -> Dag:
        return Dag.of(
            (card.id for card in self.cards),
            (Edge(c.from_id, c.to_id, c.from_port) for c in self.connections),
        )

    def walk(self, parent: CardPath | None = None) -> Iterator[tuple[CardPath, Card]]:
        for card in self.cards:
            path = parent.inside(card.id) if parent else CardPath.root(card.id)
            yield path, card
            body = card.inner()
            if body is not None:
                yield from body.graph.walk(path)

    def documents(self) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
        return (
            [card.document() for card in self.cards],
            [connection.document() for connection in self.connections],
        )


@dataclass(frozen=True, slots=True)
class CardBody:
    graph: CardGraph
    input_ids: tuple[str, ...] = ()
    output_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        known = {card.id for card in self.graph.cards}
        unknown = [i for i in (*self.input_ids, *self.output_ids) if i not in known]
        if unknown:
            raise InvalidWorkflowException(f"Unknown inner cards: {', '.join(unknown)}")

    def seeds(self, value: Any) -> dict[str, Any]:
        return dict.fromkeys(self.input_ids or self.graph.dag.roots, value)

    def output(self, outputs: Mapping[str, Any]) -> Any:
        values = [outputs[card_id] for card_id in self.output_ids if card_id in outputs]
        if not values:
            return None
        return values[0] if len(values) == 1 else values

    def document(self) -> dict[str, Any]:
        cards, connections = self.graph.documents()
        return {
            "cards": cards,
            "connections": connections,
            "inputIds": list(self.input_ids),
            "outputIds": list(self.output_ids),
        }
