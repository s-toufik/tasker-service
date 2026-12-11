from pycraftcore.runtime.adapter.python.factory import PythonSafeCodeFactory
from pycraftcore.runtime.adapter.remote import SandboxServer

from bootstrap.configuration.sandbox_settings import SandboxSettings


def create_sandbox_application(settings: SandboxSettings | None = None) -> SandboxServer:
    sandbox = settings or SandboxSettings.from_environment()
    return SandboxServer(
        sandbox.code, PythonSafeCodeFactory, max_concurrency=sandbox.max_concurrency
    )
