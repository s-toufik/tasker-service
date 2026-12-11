from tasker_service.application.port.inbound.list_runs_port import RunQuery
from tasker_service.application.port.outbound.run_repository import RunRepository
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.run.run_summary import RunSummary
from tasker_service.domain.service.access_policy import AccessPolicy


class ListRuns:
    def __init__(self, runs: RunRepository, policy: AccessPolicy) -> None:
        self._runs = runs
        self._policy = policy

    async def handle(self, requester: Requester, query: RunQuery) -> tuple[RunSummary, ...]:
        owner = query.owner or requester.user
        self._policy.ensure_sees(requester, owner)
        return await self._runs.summaries(owner, query.workflow_id, query.status, query.limit)
