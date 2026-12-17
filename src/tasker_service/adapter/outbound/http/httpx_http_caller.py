import json
from typing import Any

import httpx
from pycraftcore.oidc import AccessTokenProvider, TokenRequestException

from tasker_service.adapter.constant.limits import AUTHORIZATION_HEADER, MAX_RESPONSE_BYTES
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card_work import HttpAnswer, HttpRequest


class HttpxHttpCaller:
    def __init__(
        self,
        client: httpx.AsyncClient,
        tokens: AccessTokenProvider,
        signed_hosts: tuple[str, ...],
    ) -> None:
        self._client = client
        self._tokens = tokens
        self._signed_hosts = tuple(host.lower() for host in signed_hosts)

    async def call(self, request: HttpRequest) -> HttpAnswer:
        headers = await self._headers(request)
        try:
            async with self._client.stream(
                request.method,
                request.url,
                headers=headers,
                content=request.body,
                timeout=float(request.timeout),
            ) as response:
                body = await _limited(response)
                return HttpAnswer(response.status_code, _decoded(body, response.encoding))
        except httpx.HTTPError as error:
            raise CardFailureException(
                f"{request.method} {request.url} failed: {error!r}"
            ) from error

    async def _headers(self, request: HttpRequest) -> list[tuple[str, str]]:
        if not request.signed:
            return list(request.headers)
        host = (httpx.URL(request.url).host or "").lower()
        if not host.endswith(self._signed_hosts):
            raise CardFailureException(
                f"A signed call only goes to a host in the cluster, not {host}"
            )
        try:
            token = await self._tokens.access_token()
        except TokenRequestException as error:
            raise CardFailureException(f"This service could not sign in: {error}") from error
        unsigned = [
            (key, value) for key, value in request.headers if key.lower() != AUTHORIZATION_HEADER
        ]
        return [*unsigned, (AUTHORIZATION_HEADER, f"Bearer {token}")]

    async def close(self) -> None:
        await self._client.aclose()


async def _limited(response: httpx.Response) -> bytes:
    body = bytearray()
    async for chunk in response.aiter_bytes():
        body.extend(chunk)
        if len(body) > MAX_RESPONSE_BYTES:
            raise CardFailureException(f"The answer is larger than {MAX_RESPONSE_BYTES} bytes")
    return bytes(body)


def _decoded(body: bytes, encoding: str | None) -> Any:
    text = body.decode(encoding or "utf-8", errors="replace")
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError:
        return text
