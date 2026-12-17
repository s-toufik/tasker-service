from dataclasses import dataclass
from datetime import timedelta

from pycraftcore.application_configuration.model import AsgiServer
from pycraftcore.oidc import ClientCredentialsSettings, ResourceServerSettings
from pycraftcore.outbox import RelaySettings

from tasker_service.application.service.execution_settings import ExecutionSettings
from tasker_service.domain.service.access_policy import AccessPolicy

NAME_SEPARATOR: str = ","


@dataclass(frozen=True, slots=True)
class ServerParameters:
    resource_server: ResourceServerSettings
    client: ClientCredentialsSettings
    signed_hosts: tuple[str, ...]
    access: AccessPolicy
    execution: ExecutionSettings
    workers: int
    lease: timedelta
    schedule_tick: timedelta
    relay: RelaySettings
    outbox_retention: timedelta
    sandbox_url: str
    channels: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.workers < 1:
            raise ValueError("workers is 1 or more")
        if self.lease <= self.execution.lease_renewal:
            raise ValueError("A lease outlasts its renewal interval")
        if not self.sandbox_url.startswith(("http://", "https://")):
            raise ValueError("sandbox_url is an http(s) URL")

    @classmethod
    def of(cls, server: AsgiServer) -> ServerParameters:
        parameters = server.parameters
        return cls(
            resource_server=ResourceServerSettings.of(parameters["resource_server"]),
            client=ClientCredentialsSettings.of(parameters["client"]),
            signed_hosts=_names(parameters["signed_hosts"]),
            access=AccessPolicy(str(parameters["admin_group"]).strip()),
            execution=ExecutionSettings(
                worker=str(parameters["worker"]).strip(),
                run_timeout=timedelta(seconds=int(parameters["run_timeout_seconds"])),
                run_retention=timedelta(days=int(parameters["run_retention_days"])),
            ),
            workers=int(parameters["workers"]),
            lease=timedelta(seconds=int(parameters["lease_seconds"])),
            schedule_tick=timedelta(seconds=int(parameters["schedule_tick_seconds"])),
            relay=RelaySettings(
                batch_size=int(parameters["relay_batch_size"]),
                interval=float(parameters["relay_interval"]),
                max_attempts=int(parameters["relay_max_attempts"]),
            ),
            outbox_retention=timedelta(days=int(parameters["outbox_retention_days"])),
            sandbox_url=str(parameters["sandbox_url"]).strip(),
            channels=_names(parameters["channels"]),
        )


def _names(value: object) -> tuple[str, ...]:
    return tuple(name.strip() for name in str(value).split(NAME_SEPARATOR) if name.strip())
