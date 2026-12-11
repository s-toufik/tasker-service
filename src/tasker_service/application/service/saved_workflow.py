from dataclasses import dataclass

from tasker_service.domain.model.workflow.workflow import Workflow
from tasker_service.domain.model.workflow.workflow_schedule import WorkflowSchedule


@dataclass(frozen=True, slots=True)
class SavedWorkflow:
    workflow: Workflow
    problems: tuple[str, ...]
    schedule: WorkflowSchedule | None

    @property
    def runnable(self) -> bool:
        return not self.problems
