from tasker_service.domain.service.run_planner import Blocked, Fed, RunPlanner
from tests.cards import card, graph, link

PLANNER = RunPlanner()
BRANCHES = graph(
    [
        card("t", "trigger"),
        card("c", "condition"),
        card("yes", "code"),
        card("no", "code"),
        card("join", "output"),
    ],
    [
        link("t", "c"),
        link("c", "yes", "true"),
        link("c", "no", "false"),
        link("yes", "join"),
        link("no", "join"),
    ],
)


def ids(cards) -> list[str]:
    return [item.card.id if hasattr(item, "card") else item.id for item in cards]


def test_the_seeds_run_first() -> None:
    wave = PLANNER.wave(BRANCHES, {"t": None}, {})

    assert ids(wave.ready) == ["t"]
    assert wave.ready[0].input is None


def test_only_the_active_port_feeds_and_the_other_branch_is_skipped() -> None:
    settled = {"t": Fed({"x": 1}, "out"), "c": Fed({"x": 1}, "true")}

    wave = PLANNER.wave(BRANCHES, {"t": None}, settled)

    assert ids(wave.ready) == ["yes"]
    assert ids(wave.skipped) == ["no"]


def test_a_card_waits_for_every_upstream_then_takes_what_fed_it() -> None:
    settled = {"t": Fed(1, "out"), "c": Fed(1, "true"), "yes": Fed("done", "out")}

    waiting = PLANNER.wave(BRANCHES, {"t": None}, settled)
    assert (ids(waiting.ready), ids(waiting.skipped)) == ([], ["no"])

    settled["no"] = Blocked()
    wave = PLANNER.wave(BRANCHES, {"t": None}, settled)
    assert ids(wave.ready) == ["join"]
    assert wave.ready[0].input == "done"


def test_several_feeders_arrive_by_card_id() -> None:
    fan_in = graph(
        [card("a", "code"), card("b", "code"), card("j", "output")],
        [link("a", "j"), link("b", "j")],
    )

    wave = PLANNER.wave(fan_in, {}, {"a": Fed(1, "out"), "b": Fed(2, "out")})

    assert wave.ready[0].input == {"a": 1, "b": 2}


def test_a_failed_card_blocks_what_follows() -> None:
    line = graph(
        [card("t", "trigger"), card("h", "http"), card("o", "output")],
        [link("t", "h"), link("h", "o")],
    )

    wave = PLANNER.wave(line, {"t": None}, {"t": Fed(None, "out"), "h": Blocked()})

    assert ids(wave.skipped) == ["o"]
