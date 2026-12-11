from dataclasses import dataclass

from tasker_service.domain.exception.access_denied_exception import AccessDeniedException
from tasker_service.domain.model.access.requester import Requester


@dataclass(frozen=True, slots=True)
class AccessPolicy:
    admin_group: str

    def __post_init__(self) -> None:
        if not self.admin_group.strip():
            raise ValueError("The access policy needs an admin group")

    def is_admin(self, requester: Requester) -> bool:
        return self.admin_group in requester.groups

    def sees(self, requester: Requester, owner: str) -> bool:
        return requester.user == owner or self.is_admin(requester)

    def manages(self, requester: Requester, owner: str) -> bool:
        return requester.user == owner or self.is_admin(requester)

    def ensure_admin(self, requester: Requester) -> None:
        if not self.is_admin(requester):
            raise AccessDeniedException("Only an admin sees every owner")

    def ensure_sees(self, requester: Requester, owner: str) -> None:
        if not self.sees(requester, owner):
            raise AccessDeniedException("Only its owner or an admin sees it")

    def ensure_manages(self, requester: Requester, owner: str) -> None:
        if not self.manages(requester, owner):
            raise AccessDeniedException("Only its owner or an admin stops or removes it")

    def ensure_owner(self, requester: Requester, owner: str) -> None:
        if requester.user != owner:
            raise AccessDeniedException("Only its owner changes or runs it")
