import asyncio
from collections.abc import Awaitable, Callable
from contextlib import suppress
from datetime import timedelta
from functools import cached_property

from pycraftcore.application_configuration import ApplicationConfiguration
from pycraftcore.application_configuration.model import AsgiServer
from pycraftcore.jwt import TokenVerifier
from pycraftcore.logger.port import Logger
from pycraftcore.outbox.service import OutboxRelay
from pycraftcore.scheduling import PeriodicJob
from pycraftcore.web.actuator import Actuator

from bootstrap.application.application_metadata import (
    APPLICATION_AUTHORS,
    APPLICATION_NAME,
    APPLICATION_VERSION,
)
from bootstrap.configuration.server_parameters import ServerParameters
from bootstrap.di.tasker_di import TaskerDI
from tasker_service.adapter.inbound.worker.run_worker import RunWorker
from tasker_service.application.port.inbound.archive_workflow_port import ArchiveWorkflowPort
from tasker_service.application.port.inbound.cancel_run_port import CancelRunPort
from tasker_service.application.port.inbound.delete_favorite_port import DeleteFavoritePort
from tasker_service.application.port.inbound.delete_workflow_port import DeleteWorkflowPort
from tasker_service.application.port.inbound.execute_run_port import ExecuteRunPort
from tasker_service.application.port.inbound.get_run_port import GetRunPort
from tasker_service.application.port.inbound.get_workflow_port import GetWorkflowPort
from tasker_service.application.port.inbound.list_cards_port import ListCardsPort
from tasker_service.application.port.inbound.list_favorites_port import ListFavoritesPort
from tasker_service.application.port.inbound.list_owners_port import ListOwnersPort
from tasker_service.application.port.inbound.list_runs_port import ListRunsPort
from tasker_service.application.port.inbound.list_workflows_port import ListWorkflowsPort
from tasker_service.application.port.inbound.pause_workflow_port import PauseWorkflowPort
from tasker_service.application.port.inbound.purge_old_runs_port import PurgeOldRunsPort
from tasker_service.application.port.inbound.reap_lost_runs_port import ReapLostRunsPort
from tasker_service.application.port.inbound.resume_workflow_port import ResumeWorkflowPort
from tasker_service.application.port.inbound.run_draft_port import RunDraftPort
from tasker_service.application.port.inbound.run_workflow_port import RunWorkflowPort
from tasker_service.application.port.inbound.save_favorite_port import SaveFavoritePort
from tasker_service.application.port.inbound.save_workflow_port import SaveWorkflowPort
from tasker_service.application.port.inbound.start_due_runs_port import StartDueRunsPort
from tasker_service.application.use_case.archive_workflow import ArchiveWorkflow
from tasker_service.application.use_case.cancel_run import CancelRun
from tasker_service.application.use_case.delete_favorite import DeleteFavorite
from tasker_service.application.use_case.delete_workflow import DeleteWorkflow
from tasker_service.application.use_case.execute_run import ExecuteRun
from tasker_service.application.use_case.get_run import GetRun
from tasker_service.application.use_case.get_workflow import GetWorkflow
from tasker_service.application.use_case.list_cards import ListCards
from tasker_service.application.use_case.list_favorites import ListFavorites
from tasker_service.application.use_case.list_owners import ListOwners
from tasker_service.application.use_case.list_runs import ListRuns
from tasker_service.application.use_case.list_workflows import ListWorkflows
from tasker_service.application.use_case.pause_workflow import PauseWorkflow
from tasker_service.application.use_case.purge_old_runs import PurgeOldRuns
from tasker_service.application.use_case.reap_lost_runs import ReapLostRuns
from tasker_service.application.use_case.resume_workflow import ResumeWorkflow
from tasker_service.application.use_case.run_draft import RunDraft
from tasker_service.application.use_case.run_workflow import RunWorkflow
from tasker_service.application.use_case.save_favorite import SaveFavorite
from tasker_service.application.use_case.save_workflow import SaveWorkflow
from tasker_service.application.use_case.start_due_runs import StartDueRuns

WORKER_POLL: timedelta = timedelta(seconds=1)
REAPER_INTERVAL: timedelta = timedelta(seconds=15)
RETENTION_INTERVAL: timedelta = timedelta(hours=1)


class TaskerContainer(TaskerDI):
    _ready: bool = False
    _relay: OutboxRelay | None = None

    @property
    def logging(self) -> Logger:
        return self._logging

    @property
    def application_configuration(self) -> ApplicationConfiguration:
        return self._configuration

    @property
    def server(self) -> AsgiServer:
        return self._server

    @property
    def server_parameters(self) -> ServerParameters:
        return self._server_parameters

    @property
    def token_verifier(self) -> TokenVerifier:
        return self._token_verifier

    @cached_property
    def list_cards(self) -> ListCardsPort:
        return ListCards(self._catalog)

    @cached_property
    def list_workflows(self) -> ListWorkflowsPort:
        return ListWorkflows(self._workflows, self._policy)

    @cached_property
    def get_workflow(self) -> GetWorkflowPort:
        return GetWorkflow(self._workflow_access, self._workflows, self._rules)

    @cached_property
    def save_workflow(self) -> SaveWorkflowPort:
        return SaveWorkflow(self._workflow_access, self._catalog, self._keeper, self._clock)

    @cached_property
    def delete_workflow(self) -> DeleteWorkflowPort:
        return DeleteWorkflow(self._workflow_access, self._workflows, self._canceller)

    @cached_property
    def pause_workflow(self) -> PauseWorkflowPort:
        return PauseWorkflow(self._workflow_access, self._keeper, self._clock)

    @cached_property
    def resume_workflow(self) -> ResumeWorkflowPort:
        return ResumeWorkflow(self._workflow_access, self._keeper, self._clock)

    @cached_property
    def archive_workflow(self) -> ArchiveWorkflowPort:
        return ArchiveWorkflow(self._workflow_access, self._keeper, self._canceller, self._clock)

    @cached_property
    def run_workflow(self) -> RunWorkflowPort:
        return RunWorkflow(self._workflow_access, self._runs, self._rules, self._clock)

    @cached_property
    def run_draft(self) -> RunDraftPort:
        return RunDraft(self._runs, self._catalog, self._rules, self._clock)

    @cached_property
    def list_runs(self) -> ListRunsPort:
        return ListRuns(self._runs, self._policy)

    @cached_property
    def get_run(self) -> GetRunPort:
        return GetRun(self._runs, self._policy)

    @cached_property
    def cancel_run(self) -> CancelRunPort:
        return CancelRun(self._runs, self._canceller, self._policy)

    @cached_property
    def list_favorites(self) -> ListFavoritesPort:
        return ListFavorites(self._favorites)

    @cached_property
    def save_favorite(self) -> SaveFavoritePort:
        return SaveFavorite(self._favorites, self._catalog, self._clock)

    @cached_property
    def delete_favorite(self) -> DeleteFavoritePort:
        return DeleteFavorite(self._favorites)

    @cached_property
    def list_owners(self) -> ListOwnersPort:
        return ListOwners(self._owners, self._policy)

    @cached_property
    def start_due_runs(self) -> StartDueRunsPort:
        return StartDueRuns(
            self._schedule_book, self._workflows, self._rules, self._calendar, self._clock
        )

    @cached_property
    def execute_run(self) -> ExecuteRunPort:
        return ExecuteRun(
            self._queue,
            self._runs,
            self._runner,
            self._sleeper,
            self._clock,
            self._server_parameters.execution,
        )

    @cached_property
    def reap_lost_runs(self) -> ReapLostRunsPort:
        return ReapLostRuns(self._queue, self._runs, self._clock)

    @cached_property
    def purge_old_runs(self) -> PurgeOldRunsPort:
        return PurgeOldRuns(self._runs, self._clock, self._server_parameters.execution)

    @cached_property
    def actuator(self) -> Actuator:
        return Actuator(
            name=APPLICATION_NAME,
            version=APPLICATION_VERSION,
            environment=self._settings.deployment_environment,
            authors=APPLICATION_AUTHORS,
            is_ready=lambda: self.is_ready,
        )

    @cached_property
    def _jobs(self) -> list[PeriodicJob]:
        return []

    @cached_property
    def _background(self) -> list[asyncio.Task[None]]:
        return []

    async def boot(self) -> None:
        _ = self._telemetry_provider
        self._repository = await self._storage.repository()
        await self._messaging.start()
        if not self._background:
            parameters = self._server_parameters
            outbox = self._storage.outbox(self._connected)
            self._relay = self._messaging.relay(outbox, parameters.relay)
            self._background.append(asyncio.create_task(self._relay.run(), name="outbox-relay"))
            self._job("schedule-ticker", parameters.schedule_tick, self.start_due_runs.handle)
            worker = RunWorker(self.execute_run)
            for slot in range(parameters.workers):
                self._job(f"run-worker-{slot}", WORKER_POLL, worker.drain)
            self._job("lease-reaper", REAPER_INTERVAL, self.reap_lost_runs.handle)
            self._job("run-retention", RETENTION_INTERVAL, self.purge_old_runs.handle)
            self._job(
                "outbox-retention",
                RETENTION_INTERVAL,
                lambda: outbox.purge(self._clock.now() - parameters.outbox_retention),
            )
        self._ready = True
        self.logging.info("Tasker container booted")

    async def stop(self) -> None:
        self._ready = False
        for job in self._jobs:
            await job.stop()
        if self._relay is not None:
            await self._relay.stop()
        while self._background:
            task = self._background.pop()
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        await self.close()
        self.logging.info("Tasker container shut down")

    @property
    def is_ready(self) -> bool:
        return self._ready

    def _job(self, name: str, interval: timedelta, work: Callable[[], Awaitable[object]]) -> None:
        job = PeriodicJob(name, interval, work, self._logging)
        self._jobs.append(job)
        self._background.append(asyncio.create_task(job.run(), name=name))
