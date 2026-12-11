from typing import Protocol

from tasker_service.domain.model.card.card_work import NotificationRequest


class NotificationOutbox(Protocol):
    async def request(self, notification: NotificationRequest) -> None: ...
