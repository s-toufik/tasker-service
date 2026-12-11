from collections.abc import Mapping
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Any

from tasker_service.domain.model.card.card_kind import CardKind


class FieldType(StrEnum):
    TEXT = "text"
    TEMPLATE = "template"
    LONG_TEMPLATE = "long_template"
    CODE = "code"
    NUMBER = "number"
    BOOLEAN = "boolean"
    CHOICE = "choice"
    PAIRS = "pairs"
    PATH = "path"
    CRON = "cron"
    TIMEZONE = "timezone"


class CardCategory(StrEnum):
    START = "start"
    CALL = "call"
    LOGIC = "logic"
    DATA = "data"
    NOTIFY = "notify"
    STRUCTURE = "structure"


@dataclass(frozen=True, slots=True)
class FieldSpec:
    name: str
    label: str
    type: FieldType
    required: bool = False
    default: Any = None
    choices: tuple[str, ...] = ()
    choices_from: str | None = None
    minimum: int | None = None
    maximum: int | None = None
    pair: tuple[str, str] | None = None
    help: str = ""
    shown_when: tuple[str, str] | None = None

    def with_choices(self, choices: Mapping[str, tuple[str, ...]]) -> FieldSpec:
        if self.choices_from is None:
            return self
        return replace(self, choices=choices.get(self.choices_from, ()))

    def problems(self, settings: Mapping[str, Any]) -> tuple[str, ...]:
        if self.shown_when is not None and settings.get(self.shown_when[0]) != self.shown_when[1]:
            return ()
        value = settings.get(self.name)
        if _empty(value):
            return (f"{self.label} is required",) if self.required else ()
        if self.type is FieldType.CHOICE and str(value) not in self.choices:
            return (
                f"{self.label}: {value!r} is not one of {', '.join(self.choices) or 'nothing'}",
            )
        if isinstance(value, int) and not isinstance(value, bool):
            if self.minimum is not None and value < self.minimum:
                return (f"{self.label} is at least {self.minimum}",)
            if self.maximum is not None and value > self.maximum:
                return (f"{self.label} is at most {self.maximum}",)
        return ()


@dataclass(frozen=True, slots=True)
class CardSpec:
    kind: CardKind
    label: str
    description: str
    category: CardCategory
    color: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    fields: tuple[FieldSpec, ...] = ()
    creatable: bool = True
    container: bool = False

    def with_choices(self, choices: Mapping[str, tuple[str, ...]]) -> CardSpec:
        return replace(self, fields=tuple(field.with_choices(choices) for field in self.fields))

    def problems(self, settings: Mapping[str, Any]) -> tuple[str, ...]:
        return tuple(problem for field in self.fields for problem in field.problems(settings))


def _empty(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())
