import asyncio
from datetime import timedelta

import pytest

from tasker_service.application.port.inbound.run_draft_port import DraftRun
from tasker_service.domain.exception.run_not_found_exception import RunNotFoundException
from tasker_service.domain.model.run.run_status import RunStatus
from tasker_service.domain.model.run.run_step import StepStatus
from tests.application.world import ADMIN, SOMEONE, YOU, World
from tests.cards import card, link


def branching() -> DraftRun:
    return DraftRun(
        "Check",
        [
            card("t", "trigger"),
            card("h", "http", url="https://api.test/items"),
            card("c", "condition", path="body.count", operator="greater_than", value="1"),
            card("n", "notification", channel="slack", subject="{{ h.body.count }} items"),
            card("quiet", "code"),
            card("o", "output", name="count", path="body.count"),
        ],
        [
            link("t", "h"),
            link("h", "c"),
            link("c", "n", "true"),
            link("c", "quiet", "false"),
            link("h", "o"),
        ],
    )


async def statuses(world: World, run_id: str) -> dict[str, StepStatus]:
    return {step.card_path: step.status for step in (await world.get_run.handle(YOU, run_id)).steps}


async def test_a_run_follows_the_active_branch_and_names_its_output() -> None:
    world = World()
    run = await world.run_draft.handle(YOU, branching())

    assert await world.execute.handle() is True

    done = world.runs.runs[run.id]
    assert (done.status, done.output) == (RunStatus.SUCCEEDED, {"count": 2})
    assert await statuses(world, run.id) == {
        "t": StepStatus.SUCCEEDED,
        "h": StepStatus.SUCCEEDED,
        "o": StepStatus.SUCCEEDED,
        "c": StepStatus.SUCCEEDED,
        "n": StepStatus.SUCCEEDED,
        "quiet": StepStatus.SKIPPED,
    }
    assert [request.subject for request in world.outbox.requests] == ["2 items"]
    assert await world.execute.handle() is False


async def test_a_failed_card_fails_the_run_and_skips_what_follows() -> None:
    world = World()
    world.http.answer = type(world.http.answer)(503, "down")
    run = await world.run_draft.handle(YOU, branching())

    await world.execute.handle()

    done = world.runs.runs[run.id]
    assert done.status is RunStatus.FAILED
    assert "answered 503" in (done.error or "")
    assert (await statuses(world, run.id))["c"] is StepStatus.SKIPPED


async def test_groups_and_loops_record_their_inner_cards_by_path() -> None:
    world = World()
    loop = card(
        "each",
        "for_each",
        items="rows",
        cards=[card("double", "code"), card("out", "output")],
        connections=[link("double", "out")],
        inputIds=["double"],
        outputIds=["out"],
    )
    rows = card("rows", "transform", mappings=[{"from": "body.rows", "to": "rows"}])
    world.http.answer = type(world.http.answer)(200, {"rows": [1, 2]})
    run = await world.run_draft.handle(
        YOU,
        DraftRun(
            "Loop",
            [card("t", "trigger"), card("h", "http", url="https://x.test"), rows, loop],
            [link("t", "h"), link("h", "rows"), link("rows", "each")],
        ),
    )

    await world.execute.handle()

    steps = await statuses(world, run.id)
    assert world.runs.runs[run.id].status is RunStatus.SUCCEEDED
    assert {"each[0]/double", "each[1]/double", "each[1]/out"} <= set(steps)
    each = next(
        s for s in world.runs.recorded if s.card_path == "each" and s.status is StepStatus.SUCCEEDED
    )
    assert each.output == [{"doubled": 2}, {"doubled": 4}]


async def test_a_running_run_stops_when_cancelled() -> None:
    world = World()
    run = await world.run_draft.handle(
        YOU,
        DraftRun(
            "Hang", [card("t", "trigger"), card("c", "code", script="hang")], [link("t", "c")]
        ),
    )
    execution = asyncio.create_task(world.execute.handle())
    while not any(step.card_path == "c" for step in world.runs.recorded):
        await asyncio.sleep(0)

    await world.cancel.handle(YOU, run.id)
    await asyncio.wait_for(execution, 1)

    assert world.runs.runs[run.id].status is RunStatus.CANCELLED
    assert (await statuses(world, run.id))["c"] is StepStatus.CANCELLED


async def test_a_run_that_takes_too_long_fails() -> None:
    world = World(run_timeout=timedelta(milliseconds=20))
    world.sleeper.sleep = lambda seconds: asyncio.sleep(3600)
    run = await world.run_draft.handle(
        YOU,
        DraftRun(
            "Hang", [card("t", "trigger"), card("c", "code", script="hang")], [link("t", "c")]
        ),
    )

    await asyncio.wait_for(world.execute.handle(), 1)

    assert world.runs.runs[run.id].status is RunStatus.FAILED
    assert "longer than" in (world.runs.runs[run.id].error or "")


async def test_a_run_whose_lease_is_lost_fails() -> None:
    world = World()
    world.queue.lost = True
    run = await world.run_draft.handle(
        YOU,
        DraftRun(
            "Hang", [card("t", "trigger"), card("c", "code", script="hang")], [link("t", "c")]
        ),
    )

    await asyncio.wait_for(world.execute.handle(), 1)

    assert world.runs.runs[run.id].error == "The run lost its lease to the reaper"


async def test_a_queued_run_is_cancelled_at_once_and_admins_see_every_run() -> None:
    world = World()
    run = await world.run_draft.handle(YOU, DraftRun("Wait", [card("t", "trigger")], []))

    cancelled = await world.cancel.handle(ADMIN, run.id)

    assert cancelled.status is RunStatus.CANCELLED
    with pytest.raises(RunNotFoundException):
        await world.get_run.handle(SOMEONE, run.id)


async def test_the_reaper_fails_runs_whose_worker_went_silent() -> None:
    world = World()
    run = await world.run_draft.handle(YOU, DraftRun("Lost", [card("t", "trigger")], []))
    await world.queue.claim("pod-gone")
    world.queue.expired_ids = (run.id,)

    assert await world.reap.handle() == 1
    assert world.runs.runs[run.id].status is RunStatus.FAILED


async def test_a_favorite_keeps_a_whole_card_config() -> None:
    from tasker_service.application.port.inbound.save_favorite_port import FavoriteDraft

    world = World()

    favorite = await world.save_favorite.handle(
        YOU, FavoriteDraft("Ping", {"kind": "http", "url": "https://x.test"})
    )

    assert favorite.config["kind"] == "http"
    assert favorite.config["timeoutSeconds"] == 30
