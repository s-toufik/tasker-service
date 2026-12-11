from tasker_service.application.port.outbound.run_repository import RunRepository
from tasker_service.domain.exception.run_not_found_exception import RunNotFoundException
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.model.run.run_detail import RunDetail
from tasker_service.domain.service.access_policy import AccessPolicy


class GetRun:
    def __init__(self, runs: RunRepository, policy: AccessPolicy) -> None:
        self._runs = runs
        self._policy = policy

    async def handle(self, requester: Requester, run_id: str) -> RunDetail:
        run = await self._runs.find(run_id)
        if run is None or not self._policy.sees(requester, run.owner):
            raise RunNotFoundException(f"No run {run_id}")
        return RunDetail(run, await self._runs.steps(run_id))
