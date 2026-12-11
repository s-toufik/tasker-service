from pycraftcore.messaging import Event
from pycraftcore.outbox.adapter import PostgresOutbox
from pycraftcore.repository.port import AsyncTransactionalRepository

from tasker_service.adapter.constant.limits import NOTIFICATION_EVENT_TYPE
from tasker_service.application.port.outbound.clock import Clock
from tasker_service.domain.model.card.card_work import NotificationRequest


class OutboxNotificationOutbox:
    def __init__(
        self,
        repository: AsyncTransactionalRepository,
        outbox: PostgresOutbox,
        topic: str,
        source: str,
        clock: Clock,
    ) -> None:
        self._repository = repository
        self._outbox = outbox
        self._topic = topic
        self._source = source
        self._clock = clock

    async def request(self, notification: NotificationRequest) -> None:
        event = Event(
            id=notification.id,
            type=NOTIFICATION_EVENT_TYPE,
            source=self._source,
            time=self._clock.now(),
            subject=notification.id,
            data={
                "channel": notification.channel,
                "to": notification.to,
                "subject": notification.subject,
                "body": notification.body,
                "format": notification.format,
                "owner": notification.owner,
                "correlation": dict(notification.correlation),
            },
        )
        async with self._repository.transaction() as transaction:
            await self._outbox.append(transaction, self._topic, event, notification.id)
