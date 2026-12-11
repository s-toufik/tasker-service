import json
from typing import Any

import httpx

from tasker_service.adapter.constant.limits import MAX_RESPONSE_BYTES
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card_work import HttpAnswer, HttpRequest


class HttpxHttpCaller:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def call(self, request: HttpRequest) -> HttpAnswer:
        try:
            async with self._client.stream(
                request.method,
                request.url,
                headers=list(request.headers),
                content=request.body,
                timeout=float(request.timeout),
            ) as response:
                body = await _limited(response)
                return HttpAnswer(response.status_code, _decoded(body, response.encoding))
        except httpx.HTTPError as error:
            raise CardFailureException(
                f"{request.method} {request.url} failed: {error!r}"
            ) from error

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
