from functools import cached_property

from pycraftcore.application_configuration import ApplicationConfiguration
from pycraftcore.application_configuration.model import TopicOperation
from pycraftcore.logger.port import Logger
from pycraftcore.messaging.adapter import KafkaEventPublisher
from pycraftcore.outbox import OutboxStore, RelaySettings
from pycraftcore.outbox.service import OutboxRelay

KAFKA: str = "kafka"
NOTIFICATIONS: str = "notifications"


class MessagingDI:
    def __init__(self, configuration: ApplicationConfiguration, logger: Logger) -> None:
        self._configuration = configuration
        self._logger = logger

    @cached_property
    def notifications(self) -> TopicOperation:
        return self._configuration.operation.topic(NOTIFICATIONS)

    def relay(self, outbox: OutboxStore, settings: RelaySettings) -> OutboxRelay:
        return OutboxRelay(outbox, self._publisher, self._logger, settings)

    async def start(self) -> None:
        await self._publisher.start()

    async def close(self) -> None:
        publisher = self.__dict__.get("_publisher")
        if publisher is not None:
            await publisher.close()

    @cached_property
    def _publisher(self) -> KafkaEventPublisher:
        return KafkaEventPublisher(self._configuration.connector.broker(KAFKA), self._logger)
