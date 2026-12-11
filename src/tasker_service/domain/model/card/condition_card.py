from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, ClassVar, Self

from pycraftcore.templating import path_value, resolve

from tasker_service.domain.constant.card_limits import FALSE_PORT, INPUT_PORT, TRUE_PORT
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import Computed


class ConditionOperator(StrEnum):
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    CONTAINS = "contains"
    EXISTS = "exists"


@dataclass(frozen=True, kw_only=True, slots=True)
class ConditionCard(Card):
    kind: ClassVar[CardKind] = CardKind.CONDITION
    path: str = ""
    operator: ConditionOperator = ConditionOperator.EQUALS
    value: str = ""

    @classmethod
    def spec(cls) -> CardSpec:
        return CardSpec(
            CardKind.CONDITION,
            "Condition",
            "Sends its input on through true or false",
            CardCategory.LOGIC,
            "amber",
            (INPUT_PORT,),
            (TRUE_PORT, FALSE_PORT),
            (
                FieldSpec("path", "Path", FieldType.PATH, help="in the input; empty: the input"),
                FieldSpec(
                    "operator",
                    "Test",
                    FieldType.CHOICE,
                    True,
                    ConditionOperator.EQUALS.value,
                    tuple(operator.value for operator in ConditionOperator),
                ),
                FieldSpec("value", "Value", FieldType.TEMPLATE),
            ),
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(
            identity=identity,
            path=settings.text("path", "", 500).strip(),
            operator=settings.choice("operator", ConditionOperator, ConditionOperator.EQUALS),
            value=settings.text("value", "", 4000),
        )

    def settings(self) -> dict[str, Any]:
        return {"path": self.path, "operator": self.operator.value, "value": self.value}

    def work(self, scope: CardScope) -> Computed:
        subject = path_value(scope.input, self.path) if self.path else scope.input
        expected = resolve(self.value, scope.templates())
        port = TRUE_PORT if self._holds(subject, expected) else FALSE_PORT
        return Computed(scope.input, port)

    def _holds(self, subject: Any, expected: str) -> bool:
        match self.operator:
            case ConditionOperator.EXISTS:
                return subject is not None
            case ConditionOperator.EQUALS:
                return _same(subject, expected)
            case ConditionOperator.NOT_EQUALS:
                return not _same(subject, expected)
            case ConditionOperator.GREATER_THAN:
                return _number(subject) > _number(expected)
            case ConditionOperator.LESS_THAN:
                return _number(subject) < _number(expected)
            case ConditionOperator.CONTAINS:
                if isinstance(subject, str):
                    return expected in subject
                if isinstance(subject, Mapping):
                    return expected in subject
                if isinstance(subject, list | tuple):
                    return any(_same(item, expected) for item in subject)
                return False


def _same(subject: Any, expected: str) -> bool:
    if isinstance(subject, bool):
        return str(subject).lower() == expected.strip().lower()
    if isinstance(subject, int | float):
        try:
            return float(subject) == float(expected)
        except ValueError:
            return False
    return ("" if subject is None else str(subject)) == expected


def _number(value: Any) -> float:
    if isinstance(value, bool):
        raise CardFailureException(f"{value!r} is not a number")
    try:
        return float(value)
    except TypeError, ValueError:
        raise CardFailureException(f"{value!r} is not a number") from None
