import pytest

from tasker_service.domain.exception.illegal_workflow_transition_exception import (
    IllegalWorkflowTransitionException,
)
from tasker_service.domain.exception.invalid_workflow_exception import InvalidWorkflowException
from tasker_service.domain.model.workflow.workflow import Workflow, WorkflowState
from tests.cards import AT, card, graph

SCHEDULED = graph(
    [card("t", "trigger", start="schedule", cron="0 7 * * *", timezone="Europe/Paris")]
)


def workflow(cards=SCHEDULED) -> Workflow:
    return Workflow.created("wf-1", "you", " Morning ", "", cards, AT)


def test_a_new_workflow_is_active_at_version_one() -> None:
    created = workflow()

    assert (created.name, created.state, created.version) == ("Morning", WorkflowState.ACTIVE, 1)
    assert created.schedule is not None
    assert created.schedule.expression == "0 7 * * *"


def test_a_manual_trigger_has_no_schedule() -> None:
    assert workflow(graph([card("t", "trigger")])).schedule is None


def test_every_revision_counts() -> None:
    assert workflow().revised("Evening", "", SCHEDULED, AT).version == 2


def test_states_follow_their_rules() -> None:
    archived = workflow().paused(AT).resumed(AT).archived(AT)

    assert archived.state is WorkflowState.ARCHIVED
    with pytest.raises(IllegalWorkflowTransitionException):
        archived.resumed(AT)
    with pytest.raises(IllegalWorkflowTransitionException, match="read-only"):
        archived.revised("x", "", SCHEDULED, AT)
    with pytest.raises(IllegalWorkflowTransitionException):
        workflow().resumed(AT)


def test_a_workflow_needs_a_name() -> None:
    with pytest.raises(InvalidWorkflowException):
        Workflow.created("wf-1", "you", " ", "", SCHEDULED, AT)
