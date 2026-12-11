from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from tasker_service.application.service.saved_workflow import SavedWorkflow
from tasker_service.domain.model.workflow.workflow_summary import WorkflowSummary


class WorkflowDraftSchema(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    cards: list[dict[str, Any]] = Field(default_factory=list, max_length=500)
    connections: list[dict[str, Any]] = Field(default_factory=list, max_length=2000)


class ScheduleSchema(BaseModel):
    cron: str
    timezone: str
    next_run_at: datetime | None
    last_run_at: datetime | None


class WorkflowSchema(BaseModel):
    id: str
    owner: str
    name: str
    description: str
    state: str
    version: int
    cards: list[dict[str, Any]]
    connections: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    problems: list[str]
    runnable: bool
    schedule: ScheduleSchema | None

    @classmethod
    def from_domain(cls, saved: SavedWorkflow) -> WorkflowSchema:
        workflow = saved.workflow
        cards, connections = workflow.graph.documents()
        schedule = saved.schedule
        return cls(
            id=workflow.id,
            owner=workflow.owner,
            name=workflow.name,
            description=workflow.description,
            state=workflow.state.value,
            version=workflow.version,
            cards=cards,
            connections=connections,
            created_at=workflow.created_at,
            updated_at=workflow.updated_at,
            problems=list(saved.problems),
            runnable=saved.runnable,
            schedule=ScheduleSchema(
                cron=schedule.cron.expression,
                timezone=schedule.cron.timezone,
                next_run_at=schedule.next_run_at,
                last_run_at=schedule.last_run_at,
            )
            if schedule
            else None,
        )


class WorkflowSummarySchema(BaseModel):
    id: str
    owner: str
    name: str
    description: str
    state: str
    version: int
    updated_at: datetime
    next_run_at: datetime | None
    last_run_at: datetime | None

    @classmethod
    def from_domain(cls, summary: WorkflowSummary) -> WorkflowSummarySchema:
        return cls(
            id=summary.id,
            owner=summary.owner,
            name=summary.name,
            description=summary.description,
            state=summary.state.value,
            version=summary.version,
            updated_at=summary.updated_at,
            next_run_at=summary.next_run_at,
            last_run_at=summary.last_run_at,
        )


class WorkflowListSchema(BaseModel):
    workflows: list[WorkflowSummarySchema]

    @classmethod
    def from_domain(cls, summaries: tuple[WorkflowSummary, ...]) -> WorkflowListSchema:
        return cls(workflows=[WorkflowSummarySchema.from_domain(s) for s in summaries])
