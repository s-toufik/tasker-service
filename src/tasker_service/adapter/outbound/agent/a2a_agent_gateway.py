from collections.abc import Callable, Mapping
from dataclasses import replace

import httpx
from pycraftcore.a2a import A2aClient, A2aMessage, A2aReply, A2aTaskState
from pycraftcore.a2a.adapter import SdkA2aClient
from pycraftcore.application_configuration.model import A2aConnector
from pycraftcore.logger.port import Logger

from tasker_service.adapter.constant.limits import AUTO_APPROVE_KEY
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card_work import AgentQuestion

type ClientFactory = Callable[[A2aConnector], A2aClient]


class A2aAgentGateway:
    def __init__(
        self,
        connectors: Mapping[str, A2aConnector],
        logger: Logger,
        client: ClientFactory | None = None,
    ) -> None:
        self._connectors = {name: c for name, c in connectors.items() if c.base_url.strip()}
        self._logger = logger
        self._client_of = client or (lambda connector: _sdk_client(connector, logger))
        self._clients: dict[str, A2aClient] = {}

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self._connectors)

    async def ask(self, question: AgentQuestion) -> str:
        if question.agent not in self._connectors:
            raise CardFailureException(f"No agent named {question.agent!r} is reachable")
        message = A2aMessage(
            question.prompt,
            context_id=question.context_id,
            metadata={AUTO_APPROVE_KEY: question.auto_approve},
        )
        try:
            reply: A2aReply = await self._client(question.agent).send(message)
        except Exception as error:
            self._logger.warning(f"Agent {question.agent!r} did not answer: {error!r}")
            raise CardFailureException(f"{question.agent} did not answer: {error}") from error
        match reply.state:
            case A2aTaskState.COMPLETED:
                return reply.text
            case A2aTaskState.INPUT_REQUIRED | A2aTaskState.AUTH_REQUIRED:
                raise CardFailureException(
                    f"{question.agent} waits for an approval: {reply.text or reply.state}"
                )
            case _:
                raise CardFailureException(
                    f"{question.agent} ended {reply.state}: {reply.text or 'no answer'}"
                )

    async def close(self) -> None:
        for client in self._clients.values():
            await client.close()
        self._clients.clear()

    def _client(self, name: str) -> A2aClient:
        if name not in self._clients:
            self._clients[name] = self._client_of(replace(self._connectors[name], name=name))
        return self._clients[name]


def _sdk_client(connector: A2aConnector, logger: Logger) -> A2aClient:
    return SdkA2aClient(connector, logger, httpx.AsyncClient(timeout=float(connector.timeout)))
