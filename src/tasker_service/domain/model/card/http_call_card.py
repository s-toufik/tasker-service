from dataclasses import dataclass
from enum import StrEnum
from typing import Any, ClassVar, Self

from pycraftcore.templating import resolve

from tasker_service.domain.constant.card_limits import (
    DEFAULT_PORT,
    HTTP_DEFAULT_TIMEOUT,
    HTTP_MAX_TIMEOUT,
    HTTP_MIN_TIMEOUT,
    HTTP_SCHEMES,
    INPUT_PORT,
)
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import HttpRequest


class HttpMethod(StrEnum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"


@dataclass(frozen=True, kw_only=True, slots=True)
class HttpCallCard(Card):
    kind: ClassVar[CardKind] = CardKind.HTTP
    method: HttpMethod = HttpMethod.GET
    url: str = ""
    headers: tuple[tuple[str, str], ...] = ()
    body: str = ""
    timeout_seconds: int = HTTP_DEFAULT_TIMEOUT

    @classmethod
    def spec(cls) -> CardSpec:
        return CardSpec(
            CardKind.HTTP,
            "HTTP call",
            "Calls a URL and passes on its status and body",
            CardCategory.CALL,
            "blue",
            (INPUT_PORT,),
            (DEFAULT_PORT,),
            (
                FieldSpec(
                    "method",
                    "Method",
                    FieldType.CHOICE,
                    True,
                    HttpMethod.GET.value,
                    tuple(method.value for method in HttpMethod),
                ),
                FieldSpec(
                    "url",
                    "URL",
                    FieldType.TEMPLATE,
                    True,
                    "",
                    help="http(s)://…, {{ card.path }} allowed",
                ),
                FieldSpec("headers", "Headers", FieldType.PAIRS, pair=("key", "value")),
                FieldSpec("body", "Body", FieldType.LONG_TEMPLATE, default=""),
                FieldSpec(
                    "timeoutSeconds",
                    "Timeout (s)",
                    FieldType.NUMBER,
                    True,
                    HTTP_DEFAULT_TIMEOUT,
                    minimum=HTTP_MIN_TIMEOUT,
                    maximum=HTTP_MAX_TIMEOUT,
                ),
            ),
        )

    @classmethod
    def from_settings(cls, identity: CardIdentity, settings: CardSettings) -> Self:
        return cls(
            identity=identity,
            method=settings.choice("method", HttpMethod, HttpMethod.GET),
            url=settings.text("url", "", 4000).strip(),
            headers=settings.pairs("headers", "key", "value"),
            body=settings.text("body"),
            timeout_seconds=settings.number("timeoutSeconds", HTTP_DEFAULT_TIMEOUT),
        )

    def settings(self) -> dict[str, Any]:
        return {
            "method": self.method.value,
            "url": self.url,
            "headers": [{"key": key, "value": value} for key, value in self.headers],
            "body": self.body,
            "timeoutSeconds": self.timeout_seconds,
        }

    def problems(self) -> tuple[str, ...]:
        if self.url and not self.url.startswith((*HTTP_SCHEMES, "{{")):
            return ("URL starts with http:// or https://",)
        return ()

    def work(self, scope: CardScope) -> HttpRequest:
        values = scope.templates()
        url = resolve(self.url, values).strip()
        if not url.startswith(HTTP_SCHEMES):
            raise CardFailureException(f"{url!r} is not an http(s) URL")
        sends_body = self.method not in (HttpMethod.GET, HttpMethod.DELETE)
        return HttpRequest(
            self.method.value,
            url,
            tuple((key, resolve(value, values)) for key, value in self.headers),
            resolve(self.body, values) if sends_body else None,
            self.timeout_seconds,
        )
