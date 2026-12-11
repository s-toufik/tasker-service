from dataclasses import dataclass

from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_step import RunStep


@dataclass(frozen=True, slots=True)
class RunDetail:
    run: Run
    steps: tuple[RunStep, ...]
