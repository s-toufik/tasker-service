from datetime import datetime

from pydantic import BaseModel

from tasker_service.domain.model.owner.owner_summary import OwnerSummary


class OwnerSchema(BaseModel):
    owner: str
    workflows: int
    runs: int
    active_runs: int
    last_run_at: datetime | None

    @classmethod
    def from_domain(cls, owner: OwnerSummary) -> OwnerSchema:
        return cls(
            owner=owner.owner,
            workflows=owner.workflows,
            runs=owner.runs,
            active_runs=owner.active_runs,
            last_run_at=owner.last_run_at,
        )


class OwnerListSchema(BaseModel):
    owners: list[OwnerSchema]

    @classmethod
    def from_domain(cls, owners: tuple[OwnerSummary, ...]) -> OwnerListSchema:
        return cls(owners=[OwnerSchema.from_domain(owner) for owner in owners])
