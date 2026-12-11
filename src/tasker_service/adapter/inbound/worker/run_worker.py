from tasker_service.application.port.inbound.execute_run_port import ExecuteRunPort


class RunWorker:
    def __init__(self, execute: ExecuteRunPort) -> None:
        self._execute = execute

    async def drain(self) -> None:
        while await self._execute.handle():
            pass
