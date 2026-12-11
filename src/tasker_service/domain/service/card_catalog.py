from collections.abc import Mapping
from typing import Any

from tasker_service.domain.constant.card_limits import DEFAULT_PORT, MAX_DEPTH
from tasker_service.domain.exception.invalid_card_exception import InvalidCardException
from tasker_service.domain.exception.invalid_workflow_exception import InvalidWorkflowException
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_graph import CardGraph
from tasker_service.domain.model.card.card_identity import CardIdentity, CardPosition
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardSpec
from tasker_service.domain.model.card.connection import Connection


class CardCatalog:
    def __init__(
        self, kinds: tuple[type[Card], ...], choices: Mapping[str, tuple[str, ...]]
    ) -> None:
        self._kinds = {kind.kind: kind for kind in kinds}
        if len(self._kinds) != len(kinds):
            raise ValueError("A card kind is registered twice")
        self._specs = {
            kind: card.spec().with_choices(choices) for kind, card in self._kinds.items()
        }

    def specs(self) -> tuple[CardSpec, ...]:
        return tuple(self._specs.values())

    def spec(self, kind: CardKind) -> CardSpec:
        return self._specs[kind]

    def card(self, raw: Any) -> Card:
        return self._card(raw, 0)

    def config(self, raw: Any) -> Card:
        return self._card({"id": "card", "config": raw}, 0)

    def graph(self, cards: Any, connections: Any) -> CardGraph:
        return self._graph(cards, connections, 0)

    def _graph(self, cards: Any, connections: Any, depth: int) -> CardGraph:
        if depth > MAX_DEPTH:
            raise InvalidWorkflowException(f"Groups nest at most {MAX_DEPTH} deep")
        if not isinstance(cards, list) or not isinstance(connections, list):
            raise InvalidWorkflowException("cards and connections are lists")
        return CardGraph(
            tuple(self._card(raw, depth) for raw in cards),
            tuple(_connection(raw) for raw in connections),
        )

    def _card(self, raw: Any, depth: int) -> Card:
        if not isinstance(raw, Mapping):
            raise InvalidCardException("A card is an object")
        config = raw.get("config")
        card_id = raw.get("id")
        if not isinstance(card_id, str) or not isinstance(config, Mapping):
            raise InvalidCardException("A card has an id and a config")
        try:
            kind = self._kinds[CardKind(config.get("kind"))]
        except ValueError, KeyError:
            raise InvalidCardException(f"{card_id}: unknown kind {config.get('kind')!r}") from None
        identity = CardIdentity(card_id, _label(raw), _position(raw))
        settings = CardSettings(
            config, lambda cards, connections: self._graph(cards, connections, depth + 1)
        )
        try:
            return kind.from_settings(identity, settings)
        except InvalidCardException as error:
            raise InvalidCardException(f"{card_id}: {error}") from None


def _label(raw: Mapping[str, Any]) -> str:
    label = raw.get("label") or ""
    if not isinstance(label, str):
        raise InvalidCardException("A label is text")
    return label.strip()


def _position(raw: Mapping[str, Any]) -> CardPosition:
    x, y = raw.get("x", 0), raw.get("y", 0)
    if (
        isinstance(x, bool)
        or isinstance(y, bool)
        or not isinstance(x, int | float)
        or not isinstance(y, int | float)
    ):
        raise InvalidCardException("A card's x and y are numbers")
    return CardPosition(float(x), float(y))


def _connection(raw: Any) -> Connection:
    if not isinstance(raw, Mapping):
        raise InvalidWorkflowException("A connection is an object")
    values = (
        raw.get("id"),
        raw.get("fromId"),
        raw.get("toId"),
        raw.get("fromPort") or DEFAULT_PORT,
    )
    if not all(isinstance(value, str) for value in values):
        raise InvalidWorkflowException("A connection has an id, a fromId, a toId and a fromPort")
    return Connection(*values)
