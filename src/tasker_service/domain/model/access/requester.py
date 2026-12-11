from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Requester:
    user: str
    groups: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        if not self.user.strip():
            raise ValueError("A requester needs a user")
