import uuid
from collections.abc import Callable

from fastapi import APIRouter

from bootstrap.application.fastapi.router.gateway_identity import CurrentRequester
from bootstrap.application.fastapi.router.run_router import PageSize
from bootstrap.application.fastapi.schema.owner_schema import OwnerListSchema
from bootstrap.application.fastapi.schema.run_schema import RunListSchema
from bootstrap.application.fastapi.schema.workflow_schema import WorkflowListSchema
from tasker_service.application.port.inbound.list_owners_port import ListOwnersPort
from tasker_service.application.port.inbound.list_runs_port import (
    DEFAULT_PAGE_SIZE,
    ListRunsPort,
    RunQuery,
)
from tasker_service.application.port.inbound.list_workflows_port import ListWorkflowsPort
from tasker_service.domain.model.run.run_status import RunStatus
from tasker_service.domain.model.workflow.workflow import WorkflowState

ADMIN_TAG: str = "Admin"
ADMIN_PATH: str = "/v1/admin"


def admin_router(
    owners: Callable[[], ListOwnersPort],
    workflows: Callable[[], ListWorkflowsPort],
    runs: Callable[[], ListRunsPort],
) -> APIRouter:
    router = APIRouter(prefix=ADMIN_PATH, tags=[ADMIN_TAG])

    @router.get("/owners")
    async def list_owners(requester: CurrentRequester) -> OwnerListSchema:
        return OwnerListSchema.from_domain(await owners().handle(requester))

    @router.get("/workflows")
    async def list_workflows(
        requester: CurrentRequester, owner: str, state: WorkflowState | None = None
    ) -> WorkflowListSchema:
        return WorkflowListSchema.from_domain(await workflows().handle(requester, owner, state))

    @router.get("/runs")
    async def list_runs(
        requester: CurrentRequester,
        owner: str,
        workflow_id: uuid.UUID | None = None,
        status: RunStatus | None = None,
        limit: PageSize = DEFAULT_PAGE_SIZE,
    ) -> RunListSchema:
        query = RunQuery(owner, str(workflow_id) if workflow_id else None, status, limit)
        return RunListSchema.from_domain(await runs().handle(requester, query))

    return router
