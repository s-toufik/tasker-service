from dataclasses import dataclass

SEPARATOR: str = "/"


@dataclass(frozen=True, slots=True)
class CardPath:
    text: str

    def __post_init__(self) -> None:
        if not self.text or self.text.startswith(SEPARATOR) or self.text.endswith(SEPARATOR):
            raise ValueError(f"not a card path: {self.text!r}")

    @classmethod
    def root(cls, card_id: str) -> CardPath:
        return cls(card_id)

    def inside(self, card_id: str) -> CardPath:
        return CardPath(f"{self.text}{SEPARATOR}{card_id}")

    def at(self, index: int) -> CardPath:
        return CardPath(f"{self.text}[{index}]")

    def __str__(self) -> str:
        return self.text
