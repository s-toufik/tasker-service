from datetime import UTC, datetime

import pytest

from tasker_service.application.port.inbound.save_workflow_port import WorkflowDraft
from tasker_service.domain.exception.access_denied_exception import AccessDeniedException
from tasker_service.domain.exception.workflow_not_found_exception import WorkflowNotFoundException
from tasker_service.domain.exception.workflow_not_runnable_exception import (
    WorkflowNotRunnableException,
)
from tasker_service.domain.model.run.run_status import RunStatus
from tasker_service.domain.model.workflow.workflow import WorkflowState
from tests.application.world import ADMIN, SOMEONE, YOU, World
from tests.cards import card, link

SCHEDULED = [
    card("t", "trigger", start="schedule", cron="0 8 * * *", timezone="UTC"),
    card("o", "output"),
]


def draft(cards=None, connections=None, name="Morning") -> WorkflowDraft:
    return WorkflowDraft(
        "wf-1",
        name,
        "",
        cards or SCHEDULED,
        [link("t", "o")] if connections is None else connections,
    )


async def test_a_complete_scheduled_workflow_is_armed() -> None:
    world = World()

    saved = await world.save.handle(YOU, draft())

    assert saved.problems == ()
    assert saved.schedule is not None
    assert saved.schedule.next_run_at == datetime(2026, 12, 10, 8, 0, tzinfo=UTC)


async def test_an_unfinished_workflow_is_saved_but_not_armed() -> None:
    world = World()

    saved = await world.save.handle(YOU, draft(connections=[]))

    assert saved.problems == ("Output (o): not connected to the Trigger",)
    assert world.workflows.workflows["wf-1"].version == 1
    assert saved.schedule is not None and not saved.schedule.armed
    with pytest.raises(WorkflowNotRunnableException) as caught:
        await world.run_workflow.handle(YOU, "wf-1")
    assert caught.value.problems == saved.problems


async def test_only_the_owner_revises_and_others_do_not_see_it() -> None:
    world = World()
    await world.save.handle(YOU, draft())

    revised = await world.save.handle(YOU, draft(name="Evening"))

    assert revised.workflow.version == 2
    with pytest.raises(WorkflowNotFoundException):
        await world.save.handle(SOMEONE, draft())
    with pytest.raises(WorkflowNotFoundException):
        await world.pause.handle(SOMEONE, "wf-1")
    with pytest.raises(AccessDeniedException):
        await world.save.handle(ADMIN, draft())


async def test_an_admin_stops_and_removes_but_never_runs_what_others_own() -> None:
    world = World()
    await world.save.handle(YOU, draft())

    paused = await world.pause.handle(ADMIN, "wf-1")
    archived = await world.archive.handle(ADMIN, "wf-1")

    assert paused.workflow.state is WorkflowState.PAUSED
    assert archived.workflow.state is WorkflowState.ARCHIVED
    with pytest.raises(AccessDeniedException):
        await world.run_workflow.handle(ADMIN, "wf-1")
    await world.delete.handle(ADMIN, "wf-1")
    assert "wf-1" not in world.workflows.workflows


async def test_pausing_disarms_and_resuming_arms_again() -> None:
    world = World()
    await world.save.handle(YOU, draft())

    paused = await world.pause.handle(YOU, "wf-1")
    assert paused.schedule is not None and not paused.schedule.armed

    resumed = await world.resume.handle(YOU, "wf-1")
    assert resumed.schedule is not None and resumed.schedule.armed


async def test_archiving_cancels_what_is_waiting() -> None:
    world = World()
    await world.save.handle(YOU, draft())
    run = await world.run_workflow.handle(YOU, "wf-1")

    archived = await world.archive.handle(YOU, "wf-1")

    assert archived.workflow.state is WorkflowState.ARCHIVED
    assert world.runs.runs[run.id].status is RunStatus.CANCELLED
    with pytest.raises(WorkflowNotRunnableException):
        await world.run_workflow.handle(YOU, "wf-1")


async def test_the_scheduler_starts_due_workflows_once() -> None:
    world = World()
    await world.save.handle(YOU, draft())
    world.clock.current = datetime(2026, 12, 10, 8, 0, 30, tzinfo=UTC)

    assert await world.start_due.handle() == 1
    assert await world.start_due.handle() == 0
    schedule = world.workflows.schedules["wf-1"]
    assert schedule.next_run_at == datetime(2026, 12, 11, 8, 0, tzinfo=UTC)
    assert [run.trigger.value for run in world.runs.runs.values()] == ["schedule"]


async def test_the_scheduler_disarms_a_workflow_that_cannot_run() -> None:
    world = World()
    await world.save.handle(YOU, draft())
    workflow = world.workflows.workflows["wf-1"]
    from dataclasses import replace

    world.workflows.workflows["wf-1"] = replace(workflow, state=WorkflowState.PAUSED)
    world.clock.current = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)

    assert await world.start_due.handle() == 0
    assert not world.workflows.schedules["wf-1"].armed
