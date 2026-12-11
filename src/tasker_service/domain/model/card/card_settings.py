from collections.abc import Callable, Mapping
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from tasker_service.domain.constant.card_limits import MAX_PAIRS, MAX_TEXT_LENGTH
from tasker_service.domain.exception.invalid_card_exception import InvalidCardException

if TYPE_CHECKING:
    from tasker_service.domain.model.card.card_graph import CardGraph

type GraphReader = Callable[[Any, Any], CardGraph]


class CardSettings:
    def __init__(self, values: Mapping[str, Any], read_graph: GraphReader) -> None:
        self._values = values
        self._read_graph = read_graph

    def text(self, name: str, default: str = "", limit: int = MAX_TEXT_LENGTH) -> str:
        value = self._values.get(name, default)
        if value is None:
            return default
        if not isinstance(value, str):
            raise InvalidCardException(f"{name} is text")
        if len(value) > limit:
            raise InvalidCardException(f"{name} has at most {limit} characters")
        return value

    def optional_text(self, name: str, limit: int = MAX_TEXT_LENGTH) -> str | None:
        value = self.text(name, "", limit).strip()
        return value or None

    def number(self, name: str, default: int) -> int:
        value = self._values.get(name, default)
        if value is None:
            return default
        if isinstance(value, bool) or not isinstance(value, int | float) or value != int(value):
            raise InvalidCardException(f"{name} is a whole number")
        return int(value)

    def flag(self, name: str, default: bool = False) -> bool:
        value = self._values.get(name, default)
        if value is None:
            return default
        if not isinstance(value, bool):
            raise InvalidCardException(f"{name} is true or false")
        return value

    def choice[E: StrEnum](self, name: str, kind: type[E], default: E) -> E:
        value = self._values.get(name) or default
        try:
            return kind(value)
        except ValueError:
            allowed = ", ".join(member.value for member in kind)
            raise InvalidCardException(f"{name} is one of {allowed}") from None

    def pairs(self, name: str, first: str, second: str) -> tuple[tuple[str, str], ...]:
        pairs: list[tuple[str, str]] = []
        for item in self._list(name):
            if not isinstance(item, Mapping):
                raise InvalidCardException(f"each {name} entry is an object")
            key = item.get(first) or ""
            value = item.get(second) or ""
            if not isinstance(key, str) or not isinstance(value, str):
                raise InvalidCardException(f"{name}: {first} and {second} are text")
            if key.strip():
                pairs.append((key.strip(), value))
        if len(pairs) > MAX_PAIRS:
            raise InvalidCardException(f"{name} has at most {MAX_PAIRS} entries")
        return tuple(pairs)

    def ids(self, name: str) -> tuple[str, ...]:
        values = self._list(name)
        if not all(isinstance(value, str) for value in values):
            raise InvalidCardException(f"{name} is a list of card ids")
        return tuple(values)

    def graph(self, cards: str, connections: str) -> CardGraph:
        return self._read_graph(self._list(cards), self._list(connections))

    def _list(self, name: str) -> list[Any]:
        value = self._values.get(name)
        if value is None:
            return []
        if not isinstance(value, list):
            raise InvalidCardException(f"{name} is a list")
        return value
