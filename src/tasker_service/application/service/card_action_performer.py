from tasker_service.application.port.outbound.agent_gateway import AgentGateway
from tasker_service.application.port.outbound.code_sandbox import CodeSandbox
from tasker_service.application.port.outbound.http_caller import HttpCaller
from tasker_service.application.port.outbound.notification_outbox import NotificationOutbox
from tasker_service.application.port.outbound.sleeper import Sleeper
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card_work import (
    AgentQuestion,
    CodeExecution,
    Computed,
    HttpRequest,
    NotificationRequest,
    Wait,
    Work,
)


class CardActionPerformer:
    def __init__(
        self,
        http: HttpCaller,
        code: CodeSandbox,
        agents: AgentGateway,
        notifications: NotificationOutbox,
        sleeper: Sleeper,
    ) -> None:
        self._http = http
        self._code = code
        self._agents = agents
        self._notifications = notifications
        self._sleeper = sleeper

    async def perform(self, work: Work) -> Computed:
        match work:
            case Computed():
                return work
            case HttpRequest():
                return work.outcome(await self._http.call(work))
            case CodeExecution():
                return work.outcome(await self._code.execute(work))
            case AgentQuestion():
                return work.outcome(await self._agents.ask(work))
            case NotificationRequest():
                await self._notifications.request(work)
                return work.outcome()
            case Wait():
                await self._sleeper.sleep(work.seconds)
                return work.outcome()
            case _:
                raise CardFailureException(f"Nothing performs {type(work).__name__}")
