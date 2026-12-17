from collections.abc import AsyncGenerator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware import Middleware
from fastapi.routing import APIRoute, iter_route_contexts
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from pycraftcore.logger.port import Logger
from pycraftcore.web.actuator import ACTUATOR_PATH, Actuator
from pycraftcore.web.middleware import BearerTokenMiddleware
from pycraftcore.web.schema import ApiSettings
from pycraftcore.web_fastapi import actuator_router, create_app

from bootstrap.application.fastapi.exception_handlers import EXCEPTION_HANDLERS
from bootstrap.application.fastapi.router.admin_router import ADMIN_PATH, admin_router
from bootstrap.application.fastapi.router.card_router import CARDS_PATH, card_router
from bootstrap.application.fastapi.router.favorite_router import FAVORITES_PATH, favorite_router
from bootstrap.application.fastapi.router.run_router import RUNS_PATH, run_router
from bootstrap.application.fastapi.router.workflow_router import WORKFLOWS_PATH, workflow_router
from bootstrap.container.tasker_container import TaskerContainer

PROTECTED_PATHS: tuple[str, ...] = (
    CARDS_PATH,
    WORKFLOWS_PATH,
    RUNS_PATH,
    FAVORITES_PATH,
    ADMIN_PATH,
)


def create_fastapi_api(
    api: ApiSettings,
    *,
    lifespan: Callable[[], AbstractAsyncContextManager[None]],
    container: TaskerContainer,
) -> FastAPI:
    actuator: Actuator = container.actuator
    logger: Logger = container.logging
    app: FastAPI = create_app(
        api,
        routes=[
            card_router(lambda: container.list_cards),
            workflow_router(
                lambda: container.list_workflows,
                lambda: container.get_workflow,
                lambda: container.save_workflow,
                lambda: container.delete_workflow,
                lambda: container.run_workflow,
                lambda: container.pause_workflow,
                lambda: container.resume_workflow,
                lambda: container.archive_workflow,
            ),
            run_router(
                lambda: container.list_runs,
                lambda: container.get_run,
                lambda: container.cancel_run,
                lambda: container.run_draft,
            ),
            favorite_router(
                lambda: container.list_favorites,
                lambda: container.save_favorite,
                lambda: container.delete_favorite,
            ),
            admin_router(
                lambda: container.list_owners,
                lambda: container.list_workflows,
                lambda: container.list_runs,
            ),
            actuator_router(actuator),
        ],
        lifespan=lambda: _logging_routes(lifespan, app, logger),
        middleware=[
            Middleware(
                BearerTokenMiddleware,
                verifier=container.token_verifier,
                protected=[f"{api.base_path}{path}" for path in PROTECTED_PATHS],
                required_role=container.server_parameters.resource_server.required_role,
            )
        ],
        exception_handlers=EXCEPTION_HANDLERS,
    )
    FastAPIInstrumentor.instrument_app(
        app, excluded_urls=ACTUATOR_PATH, exclude_spans=["receive", "send"]
    )
    return app


@asynccontextmanager
async def _logging_routes(
    lifespan: Callable[[], AbstractAsyncContextManager[None]], app: FastAPI, logger: Logger
) -> AsyncGenerator[None]:
    async with lifespan():
        for route in iter_route_contexts(app.routes):
            if isinstance(route.route, APIRoute):
                methods = " ".join(sorted(set(route.methods or ()) - {"OPTIONS", "HEAD"}))
                logger.info(f"Route {methods} {route.path} included")
        yield
