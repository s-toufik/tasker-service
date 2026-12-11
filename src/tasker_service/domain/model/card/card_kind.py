from enum import StrEnum


class CardKind(StrEnum):
    TRIGGER = "trigger"
    HTTP = "http"
    CODE = "code"
    TRANSFORM = "transform"
    CONDITION = "condition"
    DELAY = "delay"
    AGENT = "agent"
    NOTIFICATION = "notification"
    FOR_EACH = "for_each"
    GROUP = "group"
    OUTPUT = "output"
