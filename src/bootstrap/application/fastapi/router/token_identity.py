from typing import Annotated

from fastapi import Depends, Request
from pycraftcore.jwt import TokenClaims
from pycraftcore.web.constant import TOKEN_CLAIMS_STATE

from tasker_service.domain.model.access.requester import Requester


def _claims(request: Request) -> TokenClaims:
    return getattr(request.state, TOKEN_CLAIMS_STATE)


def _requester(claims: Annotated[TokenClaims, Depends(_claims)]) -> Requester:
    return Requester(claims.principal, claims.groups)


CurrentRequester = Annotated[Requester, Depends(_requester)]
