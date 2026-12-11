from tasker_service.domain.service.workflow_rules import WorkflowRules
from tests.cards import CATALOG, card, graph, link

RULES = WorkflowRules(CATALOG)


def test_a_complete_workflow_has_no_problems() -> None:
    complete = graph(
        [
            card("t", "trigger", start="schedule", cron="0 7 * * *", timezone="Europe/Paris"),
            card("h", "http", url="https://example.com"),
            card("c", "condition", path="status", operator="equals", value="200"),
            card("n", "notification", channel="slack", subject="Up"),
        ],
        [link("t", "h"), link("h", "c"), link("c", "n", "true")],
    )

    assert RULES.problems(complete) == ()


def test_an_unfinished_workflow_lists_what_is_missing() -> None:
    unfinished = graph(
        [
            card("t", "trigger", start="schedule", cron="every day"),
            card("h", "http", url="example.com", timeoutSeconds=601),
            card("n", "notification", channel="pigeon"),
            card("o", "output"),
        ],
        [link("t", "h"), link("h", "n", "yes")],
    )

    problems = RULES.problems(unfinished)

    assert "Output (o): not connected to the Trigger" in problems
    assert "HTTP call (h) has no 'yes' port" in problems
    assert any("cron expression has 5 fields" in p for p in problems)
    assert "HTTP call (h): Timeout (s) is at most 600" in problems
    assert "HTTP call (h): URL starts with http:// or https://" in problems
    assert "Notification (n): Channel: 'pigeon' is not one of slack" in problems
    assert "Notification (n): Subject is required" in problems


def test_a_workflow_needs_one_trigger_and_no_loop() -> None:
    looped = graph(
        [card("a", "code"), card("b", "code")],
        [link("a", "b"), link("b", "a")],
    )

    problems = RULES.problems(looped)

    assert "A workflow starts with exactly one Trigger card" in problems
    assert "These cards form a loop: a, b" in problems


def test_nothing_connects_into_a_trigger_and_a_group_holds_none() -> None:
    wrong = graph(
        [
            card("t", "trigger"),
            card("g", "group", cards=[card("inner", "trigger")], connections=[]),
        ],
        [link("t", "g"), link("g", "t")],
    )

    problems = RULES.problems(wrong)

    assert "Nothing connects into a Trigger (t)" in problems
    assert "A Trigger card belongs at the top of the workflow, not in g" in problems
