from datetime import timedelta

import pytest

from tasker_service.domain.exception.illegal_run_transition_exception import (
    IllegalRunTransitionException,
)
from tasker_service.domain.model.run.run import Run
from tasker_service.domain.model.run.run_outcome import RunOutcome
from tasker_service.domain.model.run.run_status import RunStatus
from tasker_service.domain.model.run.run_trigger import RunTrigger
from tasker_service.domain.model.workflow.workflow import Workflow
from tests.cards import AT, card, graph

WORKFLOW = Workflow.created("wf-1", "you", "Morning", "", graph([card("t", "trigger")]), AT)


def test_a_run_copies_its_workflow() -> None:
    run = Run.of_workflow("run-1", WORKFLOW, RunTrigger.SCHEDULE, AT)

    assert (run.workflow_id, run.workflow_version, run.owner, run.status) == (
        "wf-1",
        1,
        "you",
        RunStatus.QUEUED,
    )
    assert run.snapshot == WORKFLOW.graph
    assert run.context().trigger == "schedule"


def test_a_queued_run_is_cancelled_at_once() -> None:
    run = Run.of_draft("run-1", "you", "Draft", WORKFLOW.graph, AT).cancel_requested(AT)

    assert run.status is RunStatus.CANCELLED


def test_a_running_run_is_asked_to_stop() -> None:
    from dataclasses import replace

    running = replace(
        Run.of_workflow("run-1", WORKFLOW, RunTrigger.MANUAL, AT), status=RunStatus.RUNNING
    )

    asked = running.cancel_requested(AT + timedelta(seconds=1))

    assert asked.cancelling
    assert asked.cancel_requested(AT + timedelta(seconds=2)).cancel_requested_at == AT + timedelta(
        seconds=1
    )
    assert asked.finished(RunOutcome.cancelled("stopped"), AT).status is RunStatus.CANCELLED


def test_a_settled_run_stays_settled() -> None:
    from dataclasses import replace

    running = replace(
        Run.of_workflow("run-1", WORKFLOW, RunTrigger.MANUAL, AT), status=RunStatus.RUNNING
    )
    done = running.finished(RunOutcome.succeeded({"result": 1}), AT)

    with pytest.raises(IllegalRunTransitionException):
        done.finished(RunOutcome.failed("late"), AT)
    with pytest.raises(IllegalRunTransitionException):
        done.cancel_requested(AT)
