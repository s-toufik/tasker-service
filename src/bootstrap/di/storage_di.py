from collections.abc import Callable
from functools import cached_property

from pycraftcore.application_configuration import ApplicationConfiguration
from pycraftcore.application_configuration.model import DatabaseOperation
from pycraftcore.logger.port import Logger
from pycraftcore.outbox.adapter import PostgresOutbox
from pycraftcore.repository.adapter import (
    PostgresRepository,
    PostgresRepositoryFactory,
    PostgresSettingsMapper,
)
from pycraftcore.repository.port import AsyncRepositoryFactory

from tasker_service.adapter.outbound.postgres.postgres_tables import PostgresTables

TASKER_POSTGRESQL: str = "tasker_postgresql"
OUTBOX: str = "outbox"

Register = Callable[[AsyncRepositoryFactory], AsyncRepositoryFactory]


class StorageDI:
    def __init__(
        self, configuration: ApplicationConfiguration, logger: Logger, register: Register
    ) -> None:
        self._configuration = configuration
        self._logger = logger
        self._register = register

    async def repository(self) -> PostgresRepository:
        factory = PostgresRepositoryFactory(PostgresSettingsMapper(self._operation)())
        self._register(factory)
        repository = await factory.connect()
        self._logger.info(f"Storing workflows in PostgreSQL '{self._operation.database}'")
        return repository

    @cached_property
    def tables(self) -> PostgresTables:
        return PostgresTables(
            workflows=self._operation.collection("workflows"),
            schedules=self._operation.collection("schedules"),
            runs=self._operation.collection("runs"),
            run_steps=self._operation.collection("run_steps"),
            favorite_cards=self._operation.collection("favorite_cards"),
        )

    def outbox(self, repository: PostgresRepository) -> PostgresOutbox:
        return PostgresOutbox(repository, self._operation.collection(OUTBOX))

    @cached_property
    def _operation(self) -> DatabaseOperation:
        return self._configuration.operation.database(TASKER_POSTGRESQL)
