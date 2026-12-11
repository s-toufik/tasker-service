from pycraftcore.web_fastapi import detail_handler
from pycraftcore.web_fastapi.app_factory import ExceptionHandler

from bootstrap.application.fastapi.not_runnable_handler import not_runnable_handler
from tasker_service.domain.exception.access_denied_exception import AccessDeniedException
from tasker_service.domain.exception.favorite_not_found_exception import FavoriteNotFoundException
from tasker_service.domain.exception.illegal_run_transition_exception import (
    IllegalRunTransitionException,
)
from tasker_service.domain.exception.illegal_workflow_transition_exception import (
    IllegalWorkflowTransitionException,
)
from tasker_service.domain.exception.invalid_card_exception import InvalidCardException
from tasker_service.domain.exception.invalid_workflow_exception import InvalidWorkflowException
from tasker_service.domain.exception.run_not_found_exception import RunNotFoundException
from tasker_service.domain.exception.workflow_not_found_exception import WorkflowNotFoundException
from tasker_service.domain.exception.workflow_not_runnable_exception import (
    WorkflowNotRunnableException,
)

EXCEPTION_HANDLERS: dict[int | type[Exception], ExceptionHandler] = {
    WorkflowNotFoundException: detail_handler(404),
    RunNotFoundException: detail_handler(404),
    FavoriteNotFoundException: detail_handler(404),
    AccessDeniedException: detail_handler(403),
    IllegalRunTransitionException: detail_handler(409),
    IllegalWorkflowTransitionException: detail_handler(409),
    WorkflowNotRunnableException: not_runnable_handler,
    InvalidCardException: detail_handler(422),
    InvalidWorkflowException: detail_handler(422),
}
