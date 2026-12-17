from functools import cached_property

import httpx
from pycraftcore.oidc import ClientCredentialsTokenProvider, JwksTokenVerifier
from pycraftcore.repository.adapter import PostgresRepository
from pycraftcore.runtime.adapter.remote import RemoteCodeFactory
from pycraftcore.scheduling.adapter import CronsimCalendar
from pycraftcore.work_queue import WorkQueueSettings
from pycraftcore.work_queue.adapter import PostgresWorkQueue

from bootstrap.application.application_metadata import APPLICATION_NAME
from bootstrap.configuration.server_parameters import ServerParameters
from bootstrap.constant import IDENTITY_TIMEOUT
from bootstrap.di.base_di import BaseDI
from bootstrap.di.messaging_di import MessagingDI
from bootstrap.di.storage_di import StorageDI
from tasker_service.adapter.outbound.clock.asyncio_sleeper import AsyncioSleeper
from tasker_service.adapter.outbound.clock.system_clock import SystemClock
from tasker_service.adapter.outbound.code.remote_code_sandbox import RemoteCodeSandbox
from tasker_service.adapter.outbound.http.httpx_http_caller import HttpxHttpCaller
from tasker_service.adapter.outbound.notification.outbox_notification_outbox import (
    OutboxNotificationOutbox,
)
from tasker_service.adapter.outbound.postgres.postgres_favorite_repository import (
    PostgresFavoriteRepository,
)
from tasker_service.adapter.outbound.postgres.postgres_owner_directory import (
    PostgresOwnerDirectory,
)
from tasker_service.adapter.outbound.postgres.postgres_run_repository import (
    PostgresRunRepository,
)
from tasker_service.adapter.outbound.postgres.postgres_schedule_book import PostgresScheduleBook
from tasker_service.adapter.outbound.postgres.postgres_workflow_repository import (
    PostgresWorkflowRepository,
)
from tasker_service.adapter.outbound.postgres.run_row_mapper import RunRowMapper
from tasker_service.adapter.outbound.postgres.workflow_row_mapper import WorkflowRowMapper
from tasker_service.application.service.card_action_performer import CardActionPerformer
from tasker_service.application.service.card_graph_runner import CardGraphRunner
from tasker_service.application.service.run_canceller import RunCanceller
from tasker_service.application.service.workflow_access import WorkflowAccess
from tasker_service.application.service.workflow_keeper import WorkflowKeeper
from tasker_service.domain.constant.card_limits import CHANNELS
from tasker_service.domain.model.card.code_card import CodeCard
from tasker_service.domain.model.card.condition_card import ConditionCard
from tasker_service.domain.model.card.delay_card import DelayCard
from tasker_service.domain.model.card.for_each_card import ForEachCard
from tasker_service.domain.model.card.group_card import GroupCard
from tasker_service.domain.model.card.http_call_card import HttpCallCard
from tasker_service.domain.model.card.notification_card import NotificationCard
from tasker_service.domain.model.card.output_card import OutputCard
from tasker_service.domain.model.card.transformation_card import TransformationCard
from tasker_service.domain.model.card.trigger_card import TriggerCard
from tasker_service.domain.service.access_policy import AccessPolicy
from tasker_service.domain.service.card_catalog import CardCatalog
from tasker_service.domain.service.run_planner import RunPlanner
from tasker_service.domain.service.workflow_rules import WorkflowRules

NOT_BOOTED: str = "The tasker container is not booted"
CARD_KINDS = (
    TriggerCard,
    HttpCallCard,
    CodeCard,
    TransformationCard,
    ConditionCard,
    DelayCard,
    NotificationCard,
    ForEachCard,
    GroupCard,
    OutputCard,
)


class TaskerDI(BaseDI):
    _repository: PostgresRepository | None = None

    @cached_property
    def _server_parameters(self) -> ServerParameters:
        return ServerParameters.of(self._server)

    @cached_property
    def _storage(self) -> StorageDI:
        return StorageDI(self._configuration, self._logging, self._register_repository)

    @cached_property
    def _messaging(self) -> MessagingDI:
        return MessagingDI(self._configuration, self._logging)

    @property
    def _connected(self) -> PostgresRepository:
        if self._repository is None:
            raise RuntimeError(NOT_BOOTED)
        return self._repository

    @cached_property
    def _clock(self) -> SystemClock:
        return SystemClock()

    @cached_property
    def _sleeper(self) -> AsyncioSleeper:
        return AsyncioSleeper()

    @cached_property
    def _calendar(self) -> CronsimCalendar:
        return CronsimCalendar()

    @cached_property
    def _policy(self) -> AccessPolicy:
        return self._server_parameters.access

    @cached_property
    def _catalog(self) -> CardCatalog:
        choices = {CHANNELS: self._server_parameters.channels}
        return CardCatalog(CARD_KINDS, choices)

    @cached_property
    def _rules(self) -> WorkflowRules:
        return WorkflowRules(self._catalog)

    @cached_property
    def _workflows(self) -> PostgresWorkflowRepository:
        return PostgresWorkflowRepository(
            self._connected, self._storage.tables, WorkflowRowMapper(self._catalog)
        )

    @cached_property
    def _runs(self) -> PostgresRunRepository:
        return PostgresRunRepository(
            self._connected, self._storage.tables, RunRowMapper(self._catalog)
        )

    @cached_property
    def _schedule_book(self) -> PostgresScheduleBook:
        return PostgresScheduleBook(
            self._connected,
            self._storage.tables,
            WorkflowRowMapper(self._catalog),
            RunRowMapper(self._catalog),
        )

    @cached_property
    def _favorites(self) -> PostgresFavoriteRepository:
        return PostgresFavoriteRepository(self._connected, self._storage.tables)

    @cached_property
    def _owners(self) -> PostgresOwnerDirectory:
        return PostgresOwnerDirectory(self._connected, self._storage.tables)

    @cached_property
    def _queue(self) -> PostgresWorkQueue:
        return PostgresWorkQueue(
            self._connected,
            WorkQueueSettings(self._storage.tables.runs, self._server_parameters.lease),
        )

    @cached_property
    def _identity_http(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=IDENTITY_TIMEOUT)

    @cached_property
    def _token_verifier(self) -> JwksTokenVerifier:
        return JwksTokenVerifier.of(self._server_parameters.resource_server, self._identity_http)

    @cached_property
    def _access_tokens(self) -> ClientCredentialsTokenProvider:
        return ClientCredentialsTokenProvider.of(
            self._server_parameters.client, self._identity_http
        )

    @cached_property
    def _http(self) -> HttpxHttpCaller:
        return HttpxHttpCaller(
            httpx.AsyncClient(follow_redirects=True),
            self._access_tokens,
            self._server_parameters.signed_hosts,
        )

    @cached_property
    def _code(self) -> RemoteCodeSandbox:
        return RemoteCodeSandbox(RemoteCodeFactory.at(self._server_parameters.sandbox_url))

    @cached_property
    def _outbox(self) -> OutboxNotificationOutbox:
        return OutboxNotificationOutbox(
            self._connected,
            self._storage.outbox(self._connected),
            self._messaging.notifications.topic,
            APPLICATION_NAME,
            self._clock,
        )

    @cached_property
    def _workflow_access(self) -> WorkflowAccess:
        return WorkflowAccess(self._workflows, self._policy)

    @cached_property
    def _keeper(self) -> WorkflowKeeper:
        return WorkflowKeeper(self._workflows, self._rules, self._calendar, self._clock)

    @cached_property
    def _canceller(self) -> RunCanceller:
        return RunCanceller(self._runs, self._clock)

    @cached_property
    def _runner(self) -> CardGraphRunner:
        performer = CardActionPerformer(self._http, self._code, self._outbox, self._sleeper)
        return CardGraphRunner(RunPlanner(), performer, self._runs, self._clock)

    async def close(self) -> None:
        for name in ("_http", "_code"):
            client = self.__dict__.get(name)
            if client is not None:
                await client.close()
        identity = self.__dict__.get("_identity_http")
        if identity is not None:
            await identity.aclose()
        await self._messaging.close()
        await self._stop_factories()
        await self._shutdown_telemetry()
