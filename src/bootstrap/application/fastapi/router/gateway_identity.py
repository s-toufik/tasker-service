from typing import Annotated

from fastapi import Depends, Request
from pycraftcore.web.constant import GATEWAY_IDENTITY_STATE
from pycraftcore.web.schema import GatewayIdentity

from tasker_service.domain.model.access.requester import Requester


def _identity(request: Request) -> GatewayIdentity:
    return getattr(request.state, GATEWAY_IDENTITY_STATE)


def _requester(identity: Annotated[GatewayIdentity, Depends(_identity)]) -> Requester:
    return Requester(identity.user, identity.groups)


Identity = Annotated[GatewayIdentity, Depends(_identity)]
CurrentRequester = Annotated[Requester, Depends(_requester)]
