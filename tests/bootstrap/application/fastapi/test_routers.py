import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime

import httpx
import pytest
from fastapi import FastAPI
from fastapi.middleware import Middleware
from pycraftcore.jwt import InvalidTokenException, TokenClaims
from pycraftcore.web.middleware import BearerTokenMiddleware
from pycraftcore.web.schema import ApiSettings
from pycraftcore.web_fastapi import create_app

from bootstrap.application.fastapi.exception_handlers import EXCEPTION_HANDLERS
from bootstrap.application.fastapi.fastapi_api import PROTECTED_PATHS
from bootstrap.application.fastapi.router.card_router import card_router
from bootstrap.application.fastapi.router.favorite_router import favorite_router
from bootstrap.application.fastapi.router.run_router import run_router
from bootstrap.application.fastapi.router.workflow_router import workflow_router
from tests.application.world import World
from tests.cards import card, link

YOU = {"Authorization": "Bearer you"}
SOMEONE = {"Authorization": "Bearer someone"}


class NamedTokens:
    async def verify(self, token: str) -> TokenClaims:
        if token not in ("you", "someone"):
            raise InvalidTokenException("the token is not valid")
        return TokenClaims(
            subject=token,
            issued_at=datetime.now(UTC),
            username=token,
            roles=frozenset({"app:tasker"}),
        )


WORKFLOW_ID = str(uuid.UUID(int=1))
SCHEDULED = {
    "name": "Morning",
    "cards": [
        card("t", "trigger", start="schedule", cron="0 8 * * *", timezone="UTC"),
        card("o", "output"),
    ],
    "connections": [link("t", "o")],
}


def application(world: World) -> FastAPI:
    return create_app(
        ApiSettings(title="tasker-service", version="test"),
        routes=[
            card_router(lambda: world.list_cards),
            workflow_router(
                lambda: world.list_workflows,
                lambda: world.get_workflow,
                lambda: world.save,
                lambda: world.delete,
                lambda: world.run_workflow,
                lambda: world.pause,
                lambda: world.resume,
                lambda: world.archive,
            ),
            run_router(
                lambda: world.list_runs,
                lambda: world.get_run,
                lambda: world.cancel,
                lambda: world.run_draft,
            ),
            favorite_router(
                lambda: world.list_favorites,
                lambda: world.save_favorite,
                lambda: world.delete_favorite,
            ),
        ],
        middleware=[
            Middleware(
                BearerTokenMiddleware,
                verifier=NamedTokens(),
                protected=list(PROTECTED_PATHS),
                required_role="app:tasker",
            )
        ],
        exception_handlers=EXCEPTION_HANDLERS,
    )


@pytest.fixture
def world() -> World:
    return World()


@pytest.fixture
async def client(world: World) -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=application(world)),
        base_url="http://tasker-service",
        headers=YOU,
    ) as client:
        yield client


async def test_the_api_needs_a_bearer_token(world: World) -> None:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=application(world)), base_url="http://tasker-service"
    ) as anonymous:
        assert (await anonymous.get("/v1/cards")).status_code == 401


async def test_the_catalog_lists_the_cards_with_their_fields(client: httpx.AsyncClient) -> None:
    cards = (await client.get("/v1/cards")).json()["cards"]

    kinds = {spec["kind"]: spec for spec in cards}
    assert {"trigger", "http", "notification", "group", "for_each"} <= kinds.keys()
    channel = next(f for f in kinds["notification"]["fields"] if f["name"] == "channel")
    assert channel["choices"] == ["slack"]
    assert kinds["group"]["creatable"] is False


async def test_a_saved_workflow_comes_back_armed(client: httpx.AsyncClient) -> None:
    saved = await client.put(f"/v1/workflows/{WORKFLOW_ID}", json=SCHEDULED)

    assert saved.status_code == 200
    body = saved.json()
    assert body["runnable"] is True
    assert body["schedule"]["cron"] == "0 8 * * *"
    assert body["schedule"]["next_run_at"] is not None
    listed = (await client.get("/v1/workflows")).json()["workflows"]
    assert [w["id"] for w in listed] == [WORKFLOW_ID]


async def test_workflow_states_are_upper_case_in_and_out(client: httpx.AsyncClient) -> None:
    saved = (await client.put(f"/v1/workflows/{WORKFLOW_ID}", json=SCHEDULED)).json()
    paused = (await client.post(f"/v1/workflows/{WORKFLOW_ID}/pause")).json()
    listed = await client.get("/v1/workflows", params={"state": "PAUSED"})

    assert saved["state"] == "ACTIVE"
    assert paused["state"] == "PAUSED"
    assert listed.status_code == 200
    assert [w["state"] for w in listed.json()["workflows"]] == ["PAUSED"]


async def test_an_unfinished_workflow_reports_its_problems(client: httpx.AsyncClient) -> None:
    unfinished = {**SCHEDULED, "connections": []}

    body = (await client.put(f"/v1/workflows/{WORKFLOW_ID}", json=unfinished)).json()
    refused = await client.post(f"/v1/workflows/{WORKFLOW_ID}/runs")

    assert body["runnable"] is False
    assert body["problems"]
    assert refused.status_code == 409
    assert refused.json()["problems"] == body["problems"]


async def test_a_broken_card_is_refused(client: httpx.AsyncClient) -> None:
    broken = {**SCHEDULED, "cards": [{"id": "x", "x": 0, "y": 0, "config": {"kind": "nope"}}]}

    refused = await client.put(f"/v1/workflows/{WORKFLOW_ID}", json=broken)

    assert refused.status_code == 422


async def test_others_cannot_see_a_workflow(world: World, client: httpx.AsyncClient) -> None:
    await client.put(f"/v1/workflows/{WORKFLOW_ID}", json=SCHEDULED)

    seen = await client.get(f"/v1/workflows/{WORKFLOW_ID}", headers=SOMEONE)

    assert seen.status_code in (403, 404)


async def test_a_run_is_queued_then_cancelled(client: httpx.AsyncClient) -> None:
    await client.put(f"/v1/workflows/{WORKFLOW_ID}", json=SCHEDULED)

    run = (await client.post(f"/v1/workflows/{WORKFLOW_ID}/runs")).json()
    cancelled = (await client.post(f"/v1/runs/{run['id']}/cancel")).json()
    detail = (await client.get(f"/v1/runs/{run['id']}")).json()

    assert run["status"] == "QUEUED"
    assert cancelled["status"] == "CANCELLED"
    assert [c["id"] for c in detail["cards"]] == ["t", "o"]


async def test_a_draft_runs_without_saving(client: httpx.AsyncClient) -> None:
    draft = {
        "cards": [card("t", "trigger"), card("o", "output")],
        "connections": [link("t", "o")],
    }

    run = await client.post("/v1/runs", json=draft)

    assert run.status_code == 202
    assert run.json()["workflow_id"] is None


async def test_favorites_are_saved_listed_and_deleted(client: httpx.AsyncClient) -> None:
    saved = await client.post(
        "/v1/favorites", json={"name": "Ping", "config": {"kind": "delay", "seconds": 5}}
    )
    favorite_id = saved.json()["id"]

    listed = (await client.get("/v1/favorites")).json()["favorites"]
    deleted = await client.delete(f"/v1/favorites/{favorite_id}")

    assert saved.status_code == 201
    assert [f["name"] for f in listed] == ["Ping"]
    assert deleted.status_code == 204
