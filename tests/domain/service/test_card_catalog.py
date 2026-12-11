import pytest

from tasker_service.domain.exception.invalid_card_exception import InvalidCardException
from tasker_service.domain.exception.invalid_workflow_exception import InvalidWorkflowException
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.group_card import GroupCard
from tasker_service.domain.model.card.http_call_card import HttpCallCard, HttpMethod
from tests.cards import CATALOG, card, graph, link


def test_a_saved_card_reads_back_as_it_was_written() -> None:
    raw = {
        "id": "fetch",
        "x": 10,
        "y": 20,
        "label": "Fetch",
        "config": {
            "kind": "http",
            "method": "POST",
            "url": "https://example.com",
            "headers": [{"key": "Accept", "value": "json"}, {"key": " ", "value": "dropped"}],
            "body": "{}",
            "timeoutSeconds": 5,
        },
    }

    read = CATALOG.card(raw)

    assert isinstance(read, HttpCallCard)
    assert (read.method, read.headers, read.title) == (
        HttpMethod.POST,
        (("Accept", "json"),),
        "Fetch",
    )
    assert CATALOG.card(read.document()) == read


def test_a_card_saved_before_ports_and_timeouts_reads_with_defaults() -> None:
    read = CATALOG.graph(
        [
            card("t", "trigger"),
            card("h", "http", method="GET", url="https://x", headers=[], body=""),
        ],
        [{"id": "c", "fromId": "t", "toId": "h"}],
    )

    assert read.connections[0].from_port == "out"
    assert isinstance(read.card("h"), HttpCallCard)
    assert read.card("h").timeout_seconds == 30


def test_a_group_holds_its_cards() -> None:
    read = CATALOG.card(
        card(
            "g",
            "group",
            name="Steps",
            cards=[card("a", "code"), card("b", "output")],
            connections=[link("a", "b")],
            inputIds=["a"],
            outputIds=["b"],
        )
    )

    assert isinstance(read, GroupCard)
    assert [inner.id for inner in read.body.graph.cards] == ["a", "b"]
    assert CATALOG.card(read.document()) == read


def test_the_catalog_offers_the_configured_choices() -> None:
    notification = CATALOG.spec(CardKind.NOTIFICATION)

    channel = next(field for field in notification.fields if field.name == "channel")
    assert channel.choices == ("slack",)
    assert {spec.kind for spec in CATALOG.specs()} == set(CardKind)


@pytest.mark.parametrize(
    "raw",
    [
        card("x", "teleport"),
        card("x", "http", timeoutSeconds="soon"),
        card("x", "http", method="FETCH"),
        card("x", "http", headers="X-Run: manual"),
        {"id": "x"},
        card("", "code"),
        card("a/b", "code"),
    ],
)
def test_a_card_of_the_wrong_shape_is_refused(raw) -> None:
    with pytest.raises(InvalidCardException):
        CATALOG.card(raw)


def test_groups_nest_only_so_deep() -> None:
    nested = card("leaf", "code")
    for depth in range(7):
        nested = card(f"g{depth}", "group", cards=[nested], connections=[])

    with pytest.raises(InvalidWorkflowException, match="nest"):
        CATALOG.card(nested)


def test_a_connection_to_an_unknown_card_is_refused() -> None:
    with pytest.raises(InvalidWorkflowException, match="unknown"):
        graph([card("t", "trigger")], [link("t", "ghost")])
