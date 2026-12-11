import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, ClassVar, Self

from pycraftcore.templating import resolve

from tasker_service.domain.constant.card_limits import (
    CHANNELS,
    DEFAULT_CHANNEL,
    DEFAULT_PORT,
    INPUT_PORT,
    NOTIFICATION_NAMESPACE,
)
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import NotificationRequest


class NotificationFormat(StrEnum):
    MARKDOWN = "markdown"
    TEXT = "text"


@dataclass(frozen=True, kw_only=True, slots=True)
class NotificationCard(Card):
    kind: ClassVar[CardKind] = CardKind.NOTIFICATION
    channel: str = DEFAULT_CHANNEL
    to: str = ""
    subject: str = ""
    body: str = ""
    format: NotificationFormat = NotificationFormat.MARKDOWN

    @classmethod
    def spec(cls) -> CardSpec:
        return CardSpec(
            CardKind.NOTIFICATION,
            "Notification",
            "Posts a message through notification-service",
            CardCategory.NOTIFY,
            "rose",
            (INPUT_PORT,),
            (DEFAULT_PORT,),
            (
                FieldSpec(
                    "channel",
                    "Channel",
                    FieldType.CHOICE,
                    True,
                    DEFAULT_CHANNEL,
                    choices_from=CHANNELS,
                ),
                FieldSpec(
                    "to",
                    "To",
                    FieldType.TEMPLATE,
                    help="#alerts on slack, you@example.com on email; empty: the default",
                ),
                FieldSpec("subject", "Subject", FieldType.TEMPLATE, True),
                FieldSpec("body", "Body", FieldType.LONG_TEMPLATE),
                FieldSpec(
                    "format",
                    "Format",
                    FieldType.CHOICE,
                    True,
                    NotificationFormat.MARKDOWN.value,
                    tuple(item.value for item in NotificationFormat),
                ),
            ),
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(
            identity=identity,
            channel=settings.text("channel", DEFAULT_CHANNEL, 100).strip(),
            to=settings.text("to", "", 200).strip(),
            subject=settings.text("subject", "", 300),
            body=settings.text("body"),
            format=settings.choice("format", NotificationFormat, NotificationFormat.MARKDOWN),
        )

    def settings(self) -> dict[str, Any]:
        return {
            "channel": self.channel,
            "to": self.to,
            "subject": self.subject,
            "body": self.body,
            "format": self.format.value,
        }

    def work(self, scope: CardScope) -> NotificationRequest:
        values = scope.templates()
        subject = resolve(self.subject, values).strip()
        if not subject:
            raise CardFailureException("The subject is empty once filled in")
        correlation = {"run_id": scope.run.run_id, "card_path": str(scope.path)}
        if scope.run.workflow_id:
            correlation["workflow_id"] = scope.run.workflow_id
        return NotificationRequest(
            str(uuid.uuid5(NOTIFICATION_NAMESPACE, f"{scope.run.run_id}/{scope.path}")),
            self.channel,
            resolve(self.to, values).strip() or None,
            subject,
            resolve(self.body, values),
            self.format.value,
            scope.run.owner,
            correlation,
        )
