from dataclasses import dataclass

from tasker_service.domain.constant.card_limits import MAX_CARD_ID_LENGTH, MAX_LABEL_LENGTH
from tasker_service.domain.exception.invalid_card_exception import InvalidCardException


@dataclass(frozen=True, slots=True)
class CardPosition:
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True, slots=True)
class CardIdentity:
    id: str
    label: str = ""
    position: CardPosition = CardPosition()

    def __post_init__(self) -> None:
        if not self.id.strip() or len(self.id) > MAX_CARD_ID_LENGTH or "/" in self.id:
            raise InvalidCardException(
                f"A card id is 1 to {MAX_CARD_ID_LENGTH} characters, without '/'"
            )
        if len(self.label) > MAX_LABEL_LENGTH:
            raise InvalidCardException(f"A label has at most {MAX_LABEL_LENGTH} characters")
