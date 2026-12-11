import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Query, status

from bootstrap.application.fastapi.router.gateway_identity import CurrentRequester
from bootstrap.application.fastapi.schema.run_schema import (
    DraftRunSchema,
    RunDetailSchema,
    RunListSchema,
    RunSchema,
)
from tasker_service.application.port.inbound.cancel_run_port import CancelRunPort
from tasker_service.application.port.inbound.get_run_port import GetRunPort
from tasker_service.application.port.inbound.list_runs_port import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    ListRunsPort,
    RunQuery,
)
from tasker_service.application.port.inbound.run_draft_port import DraftRun, RunDraftPort
from tasker_service.domain.model.run.run_status import RunStatus

RUN_TAG: str = "Run"
RUNS_PATH: str = "/v1/runs"
RUN_PATH: str = "/{run_id}"

PageSize = Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)]


def run_router(
    runs: Callable[[], ListRunsPort],
    get: Callable[[], GetRunPort],
    cancel: Callable[[], CancelRunPort],
    draft: Callable[[], RunDraftPort],
) -> APIRouter:
    router = APIRouter(prefix=RUNS_PATH, tags=[RUN_TAG])

    @router.get("")
    async def list_all(
        requester: CurrentRequester,
        workflow_id: uuid.UUID | None = None,
        status: RunStatus | None = None,
        limit: PageSize = DEFAULT_PAGE_SIZE,
    ) -> RunListSchema:
        query = RunQuery(None, str(workflow_id) if workflow_id else None, status, limit)
        return RunListSchema.from_domain(await runs().handle(requester, query))

    @router.post("", status_code=status.HTTP_202_ACCEPTED)
    async def run_draft(requester: CurrentRequester, body: DraftRunSchema) -> RunSchema:
        run = await draft().handle(requester, DraftRun(body.name, body.cards, body.connections))
        return RunSchema.from_domain(run)

    @router.get(RUN_PATH)
    async def get_one(requester: CurrentRequester, run_id: uuid.UUID) -> RunDetailSchema:
        return RunDetailSchema.from_detail(await get().handle(requester, str(run_id)))

    @router.post(f"{RUN_PATH}/cancel")
    async def cancel_one(requester: CurrentRequester, run_id: uuid.UUID) -> RunSchema:
        return RunSchema.from_domain(await cancel().handle(requester, str(run_id)))

    return router
