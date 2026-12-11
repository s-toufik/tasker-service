import httpx
import pytest

from tasker_service.adapter.constant.limits import MAX_RESPONSE_BYTES
from tasker_service.adapter.outbound.http.httpx_http_caller import HttpxHttpCaller
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card_work import HttpRequest


def caller(handler) -> HttpxHttpCaller:
    return HttpxHttpCaller(httpx.AsyncClient(transport=httpx.MockTransport(handler)))


def request(url: str = "https://example.com/items") -> HttpRequest:
    return HttpRequest("POST", url, (("Accept", "application/json"),), '{"a": 1}', 5)


async def test_a_json_answer_is_decoded() -> None:
    seen: list[httpx.Request] = []

    def handler(sent: httpx.Request) -> httpx.Response:
        seen.append(sent)
        return httpx.Response(201, json={"id": 7})

    answer = await caller(handler).call(request())

    assert (answer.status, answer.body) == (201, {"id": 7})
    assert seen[0].headers["accept"] == "application/json"
    assert seen[0].content == b'{"a": 1}'


async def test_a_text_answer_stays_text_and_an_empty_one_is_none() -> None:
    text = await caller(lambda _: httpx.Response(200, text="pong")).call(request())
    empty = await caller(lambda _: httpx.Response(204)).call(request())

    assert text.body == "pong"
    assert empty.body is None


async def test_a_network_error_fails_the_card() -> None:
    def handler(sent: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=sent)

    with pytest.raises(CardFailureException, match="POST https://example.com/items failed"):
        await caller(handler).call(request())


async def test_an_answer_too_large_fails_the_card() -> None:
    big = b"x" * (MAX_RESPONSE_BYTES + 1)

    with pytest.raises(CardFailureException, match="larger than"):
        await caller(lambda _: httpx.Response(200, content=big)).call(request())
