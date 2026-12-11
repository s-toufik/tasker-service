from dataclasses import dataclass
from enum import StrEnum
from typing import Any, ClassVar, Self

from pycraftcore.scheduling import CronSchedule, InvalidScheduleException

from tasker_service.domain.constant.card_limits import DEFAULT_PORT
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import Computed


class TriggerStart(StrEnum):
    MANUAL = "manual"
    SCHEDULE = "schedule"


@dataclass(frozen=True, kw_only=True, slots=True)
class TriggerCard(Card):
    kind: ClassVar[CardKind] = CardKind.TRIGGER
    start: TriggerStart = TriggerStart.MANUAL
    cron: str = ""
    timezone: str = "UTC"

    @classmethod
    def spec(cls) -> CardSpec:
        scheduled = ("start", TriggerStart.SCHEDULE.value)
        return CardSpec(
            CardKind.TRIGGER,
            "Trigger",
            "Where a workflow starts: by hand, or on a schedule",
            CardCategory.START,
            "green",
            (),
            (DEFAULT_PORT,),
            (
                FieldSpec(
                    "start",
                    "Starts",
                    FieldType.CHOICE,
                    True,
                    TriggerStart.MANUAL.value,
                    tuple(start.value for start in TriggerStart),
                ),
                FieldSpec(
                    "cron",
                    "Cron",
                    FieldType.CRON,
                    True,
                    "0 7 * * *",
                    shown_when=scheduled,
                    help="minute hour day month weekday",
                ),
                FieldSpec(
                    "timezone", "Timezone", FieldType.TIMEZONE, True, "UTC", shown_when=scheduled
                ),
            ),
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(
            identity=identity,
            start=settings.choice("start", TriggerStart, TriggerStart.MANUAL),
            cron=settings.text("cron", "", 120).strip(),
            timezone=settings.text("timezone", "UTC", 64).strip() or "UTC",
        )

    def settings(self) -> dict[str, Any]:
        return {"start": self.start.value, "cron": self.cron, "timezone": self.timezone}

    def problems(self) -> tuple[str, ...]:
        if self.start is not TriggerStart.SCHEDULE or not self.cron:
            return ()
        try:
            CronSchedule(self.cron, self.timezone)
        except InvalidScheduleException as error:
            return (str(error),)
        return ()

    def schedule(self) -> CronSchedule | None:
        if self.start is not TriggerStart.SCHEDULE or self.problems() or not self.cron:
            return None
        return CronSchedule(self.cron, self.timezone)

    def work(self, scope: CardScope) -> Computed:
        return Computed({"trigger": scope.run.trigger, "at": scope.run.started_at.isoformat()})
