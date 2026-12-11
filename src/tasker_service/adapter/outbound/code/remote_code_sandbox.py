from typing import Any

from pycraftcore.runtime.adapter.remote import RemoteCodeFactory
from pycraftcore.runtime.schema import CodeResult

from tasker_service.adapter.constant.limits import CODE_INPUT_NAME
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card_work import CodeExecution


class RemoteCodeSandbox:
    def __init__(self, factory: RemoteCodeFactory) -> None:
        self._factory = factory

    async def execute(self, execution: CodeExecution) -> Any:
        code = self._factory.bounded(execution.timeout)(
            code=execution.script, inputs={CODE_INPUT_NAME: execution.input}
        )
        output = await code.execute()
        if output.stderr:
            raise CardFailureException(output.stderr.strip())
        try:
            return CodeResult.from_stdout(output.stdout).value
        except (ValueError, KeyError) as error:
            raise CardFailureException(f"The script gave no result: {error}") from error

    async def close(self) -> None:
        await self._factory.close()
