import json
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, ClassVar, Self

from pycraftcore.templating import resolve, resolve_all

from tasker_service.domain.constant.card_limits import (
    CONTENT_TYPE_HEADER,
    DEFAULT_PORT,
    HTTP_DEFAULT_TIMEOUT,
    HTTP_MAX_TIMEOUT,
    HTTP_MIN_TIMEOUT,
    HTTP_SCHEMES,
    INPUT_PORT,
    JSON_MEDIA_SUFFIX,
    JSON_MEDIA_TYPE,
)
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card import Card
from tasker_service.domain.model.card.card_identity import CardIdentity
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_scope import CardScope
from tasker_service.domain.model.card.card_settings import CardSettings
from tasker_service.domain.model.card.card_spec import CardCategory, CardSpec, FieldSpec, FieldType
from tasker_service.domain.model.card.card_work import HttpRequest


class HttpSignIn(StrEnum):
    NONE = "none"
    SERVICE = "service"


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
    sign_in: HttpSignIn = HttpSignIn.NONE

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
                FieldSpec(
                    "body",
                    "Body",
                    FieldType.LONG_TEMPLATE,
                    default="",
                    help="Sent as JSON with Content-Type application/json: placeholders in its "
                    "strings are escaped",
                ),
                FieldSpec(
                    "timeoutSeconds",
                    "Timeout (s)",
                    FieldType.NUMBER,
                    True,
                    HTTP_DEFAULT_TIMEOUT,
                    minimum=HTTP_MIN_TIMEOUT,
                    maximum=HTTP_MAX_TIMEOUT,
                ),
                FieldSpec(
                    "signIn",
                    "Sign in",
                    FieldType.CHOICE,
                    True,
                    HttpSignIn.NONE.value,
                    tuple(choice.value for choice in HttpSignIn),
                    help="service sends this service's access token, only to a host in the cluster",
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
            sign_in=settings.choice("signIn", HttpSignIn, HttpSignIn.NONE),
        )

    def settings(self) -> dict[str, Any]:
        return {
            "method": self.method.value,
            "url": self.url,
            "headers": [{"key": key, "value": value} for key, value in self.headers],
            "body": self.body,
            "timeoutSeconds": self.timeout_seconds,
            "signIn": self.sign_in.value,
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
        headers = tuple((key, resolve(value, values)) for key, value in self.headers)
        return HttpRequest(
            self.method.value,
            url,
            headers,
            self._body(headers, values) if sends_body else None,
            self.timeout_seconds,
            self.sign_in is HttpSignIn.SERVICE,
        )

    def _body(self, headers: tuple[tuple[str, str], ...], values: Mapping[str, Any]) -> str:
        if not _sends_json(headers):
            return resolve(self.body, values)
        try:
            document = json.loads(self.body)
        except ValueError:
            return resolve(self.body, values)
        return json.dumps(resolve_all(document, values), ensure_ascii=False)


def _sends_json(headers: tuple[tuple[str, str], ...]) -> bool:
    for key, value in headers:
        if key.strip().lower() == CONTENT_TYPE_HEADER:
            media_type = value.partition(";")[0].strip().lower()
            return media_type == JSON_MEDIA_TYPE or media_type.endswith(JSON_MEDIA_SUFFIX)
    return False
