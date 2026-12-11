import json
import uuid

import pytest

from tasker_service.domain.constant.card_limits import NOTIFICATION_NAMESPACE
from tasker_service.domain.exception.card_failure_exception import CardFailureException
from tasker_service.domain.model.card.card_work import (
    Computed,
    HttpAnswer,
    HttpRequest,
    NotificationRequest,
    RunEach,
    RunGroup,
    Wait,
)
from tests.cards import AT, CATALOG, card, link, scope


def work(raw, value=None, path="card", context=None):
    return CATALOG.card(raw).work(scope(value, path, context))


def test_the_trigger_says_how_and_when_the_run_started() -> None:
    assert work(card("t", "trigger")) == Computed({"trigger": "manual", "at": AT.isoformat()})


def test_an_http_call_fills_in_its_templates() -> None:
    request = work(
        card(
            "h",
            "http",
            method="POST",
            url="https://api.test/{{ input.id }}",
            headers=[{"key": "X-Run", "value": "{{ t.trigger }}"}],
            body='{"id": {{ input.id }}}',
        ),
        {"id": 7},
        context={"t": {"trigger": "manual"}},
    )

    assert request == HttpRequest(
        "POST", "https://api.test/7", (("X-Run", "manual"),), '{"id": 7}', 30
    )


def test_a_json_body_escapes_what_its_placeholders_bring() -> None:
    request = work(
        card(
            "h",
            "http",
            method="POST",
            url="https://agent.test/a2a",
            headers=[{"key": "Content-Type", "value": "application/json; charset=utf-8"}],
            body='{"parts": [{"text": "Report on {{ input }}"}], "auto": true}',
        ),
        'the "api"\nand its logs',
    )

    assert json.loads(request.body) == {
        "parts": [{"text": 'Report on the "api"\nand its logs'}],
        "auto": True,
    }


def test_a_json_body_that_is_not_json_yet_is_filled_as_text() -> None:
    request = work(
        card(
            "h",
            "http",
            method="POST",
            url="https://api.test",
            headers=[{"key": "content-type", "value": "application/json"}],
            body='{"id": {{ input.id }}}',
        ),
        {"id": 7},
    )

    assert request.body == '{"id": 7}'


def test_an_http_call_fails_on_an_error_status_or_a_wrong_url() -> None:
    request = HttpRequest("GET", "https://api.test", (), None, 30)

    assert request.outcome(HttpAnswer(200, {"ok": True})) == Computed(
        {"status": 200, "body": {"ok": True}}
    )
    with pytest.raises(CardFailureException, match="answered 503"):
        request.outcome(HttpAnswer(503, ""))
    with pytest.raises(CardFailureException, match="not an http"):
        work(card("h", "http", url="{{ input }}"), "ftp://x")


@pytest.mark.parametrize(
    ("operator", "value", "subject", "port"),
    [
        ("equals", "200", 200, "true"),
        ("not_equals", "ok", "ok", "false"),
        ("greater_than", "10", 11, "true"),
        ("less_than", "10", 11, "false"),
        ("contains", "milk", ["milk", "eggs"], "true"),
        ("contains", "key", {"key": 1}, "true"),
        ("exists", "", None, "false"),
        ("equals", "true", True, "true"),
    ],
)
def test_a_condition_picks_its_port(operator, value, subject, port) -> None:
    result = work(card("c", "condition", path="v", operator=operator, value=value), {"v": subject})

    assert result == Computed({"v": subject}, port)


def test_a_condition_on_numbers_needs_numbers() -> None:
    with pytest.raises(CardFailureException, match="not a number"):
        work(card("c", "condition", operator="greater_than", value="3"), "many")


def test_a_transformation_builds_a_new_object() -> None:
    result = work(
        card("m", "transform", mappings=[{"from": "body.count", "to": "total"}]),
        {"body": {"count": 3}},
    )

    assert result == Computed({"total": 3})


def test_a_delay_passes_its_input_on() -> None:
    assert work(card("d", "delay", seconds=5), "x") == Wait(5, "x")


def test_a_notification_has_a_stable_id_and_its_correlation() -> None:
    request = work(
        card(
            "n",
            "notification",
            channel="slack",
            to="#alerts",
            subject="Run {{ input.n }}",
            body="b",
        ),
        {"n": 3},
        "loop[2]/n",
    )

    assert request == NotificationRequest(
        str(uuid.uuid5(NOTIFICATION_NAMESPACE, "run-1/loop[2]/n")),
        "slack",
        "#alerts",
        "Run 3",
        "b",
        "markdown",
        "you",
        {"run_id": "run-1", "card_path": "loop[2]/n", "workflow_id": "wf-1"},
    )
    assert request.outcome() == Computed({"notificationId": request.id})


def test_a_loop_runs_its_body_once_per_item() -> None:
    loop = card("l", "for_each", items="rows", cards=[card("c", "code")], connections=[])

    each = work(loop, {"rows": [1, 2]})

    assert isinstance(each, RunEach)
    assert each.items == (1, 2)
    with pytest.raises(CardFailureException, match="not a list"):
        work(loop, {"rows": 3})
    with pytest.raises(CardFailureException, match="at most 100"):
        work(loop, {"rows": list(range(101))})


def test_a_group_runs_its_body_with_its_input() -> None:
    group = card(
        "g",
        "group",
        cards=[card("a", "code"), card("b", "output")],
        connections=[link("a", "b")],
        inputIds=["a"],
        outputIds=["b"],
    )

    run = work(group, 5)

    assert isinstance(run, RunGroup)
    assert run.body.seeds(5) == {"a": 5}
    assert run.body.output({"a": 1, "b": 2}) == 2


def test_an_output_picks_a_path() -> None:
    assert work(card("o", "output", path="body"), {"body": 1}) == Computed(1)
