from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_detail import RunDetail
from tasker_service.domain.model.run.run_step import RunStep
from tasker_service.domain.model.run.run_summary import RunSummary


class DraftRunSchema(BaseModel):
    name: str = Field(default="Draft", min_length=1, max_length=200)
    cards: list[dict[str, Any]] = Field(default_factory=list, max_length=500)
    connections: list[dict[str, Any]] = Field(default_factory=list, max_length=2000)


class RunSchema(BaseModel):
    id: str
    workflow_id: str | None
    workflow_version: int | None
    name: str
    owner: str
    trigger: str
    status: str
    error: str | None
    requested_at: datetime
    started_at: datetime | None
    finished_at: datetime | None

    @classmethod
    def from_domain(cls, run: Run | RunSummary) -> RunSchema:
        return cls(
            id=run.id,
            workflow_id=run.workflow_id,
            workflow_version=run.workflow_version,
            name=run.name,
            owner=run.owner,
            trigger=run.trigger.value,
            status=run.status.value,
            error=run.error,
            requested_at=run.requested_at,
            started_at=run.started_at,
            finished_at=run.finished_at,
        )


class RunStepSchema(BaseModel):
    card_path: str
    kind: str
    label: str
    status: str
    output: Any = None
    error: str | None
    started_at: datetime
    finished_at: datetime | None

    @classmethod
    def from_domain(cls, step: RunStep) -> RunStepSchema:
        return cls(
            card_path=step.card_path,
            kind=step.kind,
            label=step.label,
            status=step.status.value,
            output=step.output,
            error=step.error,
            started_at=step.started_at,
            finished_at=step.finished_at,
        )


class RunDetailSchema(RunSchema):
    output: Any = None
    cards: list[dict[str, Any]]
    connections: list[dict[str, Any]]
    steps: list[RunStepSchema]

    @classmethod
    def from_detail(cls, detail: RunDetail) -> RunDetailSchema:
        cards, connections = detail.run.snapshot.documents()
        return cls(
            **RunSchema.from_domain(detail.run).model_dump(),
            output=detail.run.output,
            cards=cards,
            connections=connections,
            steps=[RunStepSchema.from_domain(step) for step in detail.steps],
        )


class RunListSchema(BaseModel):
    runs: list[RunSchema]

    @classmethod
    def from_domain(cls, runs: tuple[RunSummary, ...]) -> RunListSchema:
        return cls(runs=[RunSchema.from_domain(run) for run in runs])
