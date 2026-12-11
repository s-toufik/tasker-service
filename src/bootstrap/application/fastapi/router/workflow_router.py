import uuid
from collections.abc import Callable

from fastapi import APIRouter, status

from bootstrap.application.fastapi.router.gateway_identity import CurrentRequester
from bootstrap.application.fastapi.schema.run_schema import RunSchema
from bootstrap.application.fastapi.schema.workflow_schema import (
    WorkflowDraftSchema,
    WorkflowListSchema,
    WorkflowSchema,
)
from tasker_service.application.port.inbound.archive_workflow_port import ArchiveWorkflowPort
from tasker_service.application.port.inbound.delete_workflow_port import DeleteWorkflowPort
from tasker_service.application.port.inbound.get_workflow_port import GetWorkflowPort
from tasker_service.application.port.inbound.list_workflows_port import ListWorkflowsPort
from tasker_service.application.port.inbound.pause_workflow_port import PauseWorkflowPort
from tasker_service.application.port.inbound.resume_workflow_port import ResumeWorkflowPort
from tasker_service.application.port.inbound.run_workflow_port import RunWorkflowPort
from tasker_service.application.port.inbound.save_workflow_port import (
    SaveWorkflowPort,
    WorkflowDraft,
)
from tasker_service.domain.model.workflow.workflow import WorkflowState

WORKFLOW_TAG: str = "Workflow"
WORKFLOWS_PATH: str = "/v1/workflows"
WORKFLOW_PATH: str = "/{workflow_id}"


def workflow_router(
    workflows: Callable[[], ListWorkflowsPort],
    get: Callable[[], GetWorkflowPort],
    save: Callable[[], SaveWorkflowPort],
    delete: Callable[[], DeleteWorkflowPort],
    run: Callable[[], RunWorkflowPort],
    pause: Callable[[], PauseWorkflowPort],
    resume: Callable[[], ResumeWorkflowPort],
    archive: Callable[[], ArchiveWorkflowPort],
) -> APIRouter:
    router = APIRouter(prefix=WORKFLOWS_PATH, tags=[WORKFLOW_TAG])

    @router.get("")
    async def list_all(
        requester: CurrentRequester, state: WorkflowState | None = None
    ) -> WorkflowListSchema:
        return WorkflowListSchema.from_domain(await workflows().handle(requester, None, state))

    @router.get(WORKFLOW_PATH)
    async def get_one(requester: CurrentRequester, workflow_id: uuid.UUID) -> WorkflowSchema:
        return WorkflowSchema.from_domain(await get().handle(requester, str(workflow_id)))

    @router.put(WORKFLOW_PATH)
    async def save_one(
        requester: CurrentRequester, workflow_id: uuid.UUID, draft: WorkflowDraftSchema
    ) -> WorkflowSchema:
        saved = await save().handle(
            requester,
            WorkflowDraft(
                str(workflow_id), draft.name, draft.description, draft.cards, draft.connections
            ),
        )
        return WorkflowSchema.from_domain(saved)

    @router.delete(WORKFLOW_PATH, status_code=status.HTTP_204_NO_CONTENT)
    async def delete_one(requester: CurrentRequester, workflow_id: uuid.UUID) -> None:
        await delete().handle(requester, str(workflow_id))

    @router.post(f"{WORKFLOW_PATH}/runs", status_code=status.HTTP_202_ACCEPTED)
    async def run_one(requester: CurrentRequester, workflow_id: uuid.UUID) -> RunSchema:
        return RunSchema.from_domain(await run().handle(requester, str(workflow_id)))

    @router.post(f"{WORKFLOW_PATH}/pause")
    async def pause_one(requester: CurrentRequester, workflow_id: uuid.UUID) -> WorkflowSchema:
        return WorkflowSchema.from_domain(await pause().handle(requester, str(workflow_id)))

    @router.post(f"{WORKFLOW_PATH}/resume")
    async def resume_one(requester: CurrentRequester, workflow_id: uuid.UUID) -> WorkflowSchema:
        return WorkflowSchema.from_domain(await resume().handle(requester, str(workflow_id)))

    @router.post(f"{WORKFLOW_PATH}/archive")
    async def archive_one(requester: CurrentRequester, workflow_id: uuid.UUID) -> WorkflowSchema:
        return WorkflowSchema.from_domain(await archive().handle(requester, str(workflow_id)))

    return router
