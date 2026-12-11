from typing import Protocol

from tasker_service.domain.model.card.card_work import HttpAnswer, HttpRequest


class HttpCaller(Protocol):
    async def call(self, request: HttpRequest) -> HttpAnswer: ...
