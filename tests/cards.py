from datetime import UTC, datetime
from typing import Any

from tasker_service.domain.constant.card_limits import AGENTS, CHANNELS
from tasker_service.domain.model.card.agent_card import AgentCard
from tasker_service.domain.model.card.card_graph import CardGraph
from tasker_service.domain.model.card.card_path import CardPath
from tasker_service.domain.model.card.card_scope import CardScope, RunContext
from tasker_service.domain.model.card.code_card import CodeCard
from tasker_service.domain.model.card.condition_card import ConditionCard
from tasker_service.domain.model.card.delay_card import DelayCard
from tasker_service.domain.model.card.for_each_card import ForEachCard
from tasker_service.domain.model.card.group_card import GroupCard
from tasker_service.domain.model.card.http_call_card import HttpCallCard
from tasker_service.domain.model.card.notification_card import NotificationCard
from tasker_service.domain.model.card.output_card import OutputCard
from tasker_service.domain.model.card.transformation_card import TransformationCard
from tasker_service.domain.model.card.trigger_card import TriggerCard
from tasker_service.domain.service.card_catalog import CardCatalog

AT = datetime(2026, 12, 10, 7, 0, tzinfo=UTC)
KINDS = (
    TriggerCard,
    HttpCallCard,
    CodeCard,
    TransformationCard,
    ConditionCard,
    DelayCard,
    AgentCard,
    NotificationCard,
    ForEachCard,
    GroupCard,
    OutputCard,
)
CATALOG = CardCatalog(KINDS, {AGENTS: ("homelab",), CHANNELS: ("slack",)})
RUN = RunContext("run-1", "wf-1", "you", "manual", AT)


def card(card_id: str, kind: str, **settings: Any) -> dict[str, Any]:
    return {"id": card_id, "x": 0, "y": 0, "config": {"kind": kind, **settings}}


def link(source: str, target: str, port: str = "out") -> dict[str, str]:
    return {"id": f"{source}-{target}", "fromId": source, "toId": target, "fromPort": port}


def graph(
    cards: list[dict[str, Any]], connections: list[dict[str, str]] | None = None
) -> CardGraph:
    return CATALOG.graph(cards, connections or [])


def scope(value: Any, path: str = "card", context: dict[str, Any] | None = None) -> CardScope:
    return CardScope(RUN, CardPath(path), value, context or {})
