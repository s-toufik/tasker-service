from fastapi import Request, Response
from fastapi.responses import JSONResponse

from tasker_service.domain.exception.workflow_not_runnable_exception import (
    WorkflowNotRunnableException,
)

NOT_RUNNABLE_STATUS: int = 409


async def not_runnable_handler(_request: Request, exception: Exception) -> Response:
    problems = exception.problems if isinstance(exception, WorkflowNotRunnableException) else ()
    return JSONResponse(
        {"detail": str(exception), "problems": list(problems)}, status_code=NOT_RUNNABLE_STATUS
    )
