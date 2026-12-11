from pycraftcore.dag import CycleException

from tasker_service.domain.model.card.card_graph import CardGraph
from tasker_service.domain.model.card.card_kind import CardKind
from tasker_service.domain.model.card.card_path import CardPath
from tasker_service.domain.service.card_catalog import CardCatalog


class WorkflowRules:
    def __init__(self, catalog: CardCatalog) -> None:
        self._catalog = catalog

    def problems(self, graph: CardGraph) -> tuple[str, ...]:
        problems = list(self._start(graph))
        problems.extend(self._level(graph, None))
        for path, card in graph.walk():
            spec = self._catalog.spec(card.kind)
            for problem in (*spec.problems(card.settings()), *card.problems()):
                problems.append(f"{card.title} ({path}): {problem}")
            body = card.inner()
            if body is not None:
                problems.extend(self._level(body.graph, path))
        return tuple(problems)

    def _start(self, graph: CardGraph) -> tuple[str, ...]:
        triggers = graph.of_kind(CardKind.TRIGGER)
        if len(triggers) != 1:
            return ("A workflow starts with exactly one Trigger card",)
        reached = graph.dag.reachable([triggers[0].id])
        return tuple(
            f"{card.title} ({card.id}): not connected to the Trigger"
            for card in graph.cards
            if card.id not in reached
        )

    def _level(self, graph: CardGraph, parent: CardPath | None) -> tuple[str, ...]:
        where = f" in {parent}" if parent else ""
        problems: list[str] = []
        if parent is not None and graph.of_kind(CardKind.TRIGGER):
            problems.append(f"A Trigger card belongs at the top of the workflow, not{where}")
        try:
            graph.dag.order()
        except CycleException as error:
            problems.append(f"These cards form a loop{where}: {', '.join(error.nodes)}")
        for connection in graph.connections:
            source = self._catalog.spec(graph.card(connection.from_id).kind)
            target = self._catalog.spec(graph.card(connection.to_id).kind)
            if connection.from_port not in source.outputs:
                problems.append(
                    f"{source.label} ({connection.from_id}) has no {connection.from_port!r} port"
                )
            if not target.inputs:
                problems.append(f"Nothing connects into a {target.label} ({connection.to_id})")
        return tuple(problems)
