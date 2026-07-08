from __future__ import annotations

import re
from typing import Any

from .models import Flow, Node, NodeType, SimulationRequest, SimulationResult, SimulationStep


class FlowSimulator:
    def simulate(self, flow: Flow, request: SimulationRequest) -> SimulationResult:
        nodes = {node.id: node for node in flow.nodes}
        outgoing = {node.id: [edge for edge in flow.edges if edge.source == node.id] for node in flow.nodes}
        trigger = next((node for node in flow.nodes if node.type == NodeType.trigger), None)
        if not trigger:
            return SimulationResult(status="stopped_with_error", trace=[], variables={}, actions=[], bot_messages=[], warnings=["Flow has no trigger node."])

        current_id: str | None = trigger.id
        variables: dict[str, Any] = dict(flow.variables)
        actions: list[dict[str, Any]] = []
        bot_messages: list[str] = []
        trace: list[SimulationStep] = []
        warnings: list[str] = []
        input_index = 0
        step_number = 1

        while current_id and step_number <= request.max_steps:
            node = nodes.get(current_id)
            if not node:
                warnings.append(f"Missing node {current_id}.")
                return self._result("stopped_with_error", trace, variables, actions, bot_messages, warnings)

            next_node_id: str | None = None
            output: str | None = None
            action: dict[str, Any] | None = None
            notes: str | None = None
            user_input: str | None = None

            if node.type == NodeType.trigger:
                next_node_id = self._first_target(outgoing[node.id])
                notes = "Trigger matched."
            elif node.type == NodeType.send_message:
                output = str(node.config.get("message", ""))
                bot_messages.append(output)
                next_node_id = self._first_target(outgoing[node.id])
            elif node.type == NodeType.ask_question:
                output = str(node.config.get("message") or node.config.get("prompt") or "")
                bot_messages.append(output)
                if input_index >= len(request.user_messages):
                    trace.append(self._step(step_number, node, None, output, None, None, "Waiting for user input."))
                    return self._result("waiting_for_user", trace, variables, actions, bot_messages, warnings)
                user_input = request.user_messages[input_index]
                input_index += 1
                variables[str(node.config.get("variable"))] = user_input
                next_node_id = self._first_target(outgoing[node.id])
            elif node.type == NodeType.condition:
                selected = self._select_condition_edge(node, outgoing[node.id], variables)
                if not selected:
                    trace.append(self._step(step_number, node, None, None, None, None, "No matching condition or fallback."))
                    return self._result("stopped_with_error", trace, variables, actions, bot_messages, warnings)
                next_node_id = selected.target
                selected_condition = selected.condition or {}
                notes = f"Selected branch: {selected.label or selected_condition.get('operator', 'branch')}"
            elif node.type == NodeType.api_call:
                action = {"type": "api_call", "method": node.config.get("method"), "url": node.config.get("url"), "node_id": node.id}
                actions.append(action)
                response_variable = node.config.get("mock_response_variable") or f"{node.id}_response"
                mock_results = request.mock_api_results or {}
                variables[response_variable] = mock_results.get(node.id, mock_results.get(response_variable, node.config.get("default_mock_response", "pending")))
                next_node_id = self._first_target(outgoing[node.id])
                output = "Mock API call recorded; no real network request was made."
            elif node.type == NodeType.assign_team:
                action = {"type": "assign_team", "team": node.config.get("team"), "node_id": node.id}
                actions.append(action)
                next_node_id = self._first_target(outgoing[node.id])
                output = f"Assigned conversation to {node.config.get('team')}."
            elif node.type == NodeType.wait:
                action = {"type": "wait", "duration_seconds": node.config.get("duration_seconds"), "node_id": node.id}
                actions.append(action)
                next_node_id = self._first_target(outgoing[node.id])
                output = f"Virtual wait: {node.config.get('duration_seconds')} seconds."
            elif node.type == NodeType.end:
                trace.append(self._step(step_number, node, user_input, output, action, None, "Reached end."))
                return self._result("completed", trace, variables, actions, bot_messages, warnings)

            trace.append(self._step(step_number, node, user_input, output, action, next_node_id, notes))
            if next_node_id is None:
                warnings.append(f"Node {node.id} has no next step.")
                return self._result("stopped_with_error", trace, variables, actions, bot_messages, warnings)
            current_id = next_node_id
            step_number += 1

        return self._result("max_steps_exceeded", trace, variables, actions, bot_messages, warnings)

    def _first_target(self, edges: list[Any]) -> str | None:
        return edges[0].target if edges else None

    def _select_condition_edge(self, node: Node, edges: list[Any], variables: dict[str, Any]) -> Any | None:
        variable = node.config.get("variable")
        default_edge = None
        for edge in edges:
            condition = edge.condition or {}
            operator = condition.get("operator")
            if operator == "default":
                default_edge = edge
                continue
            value = variables.get(condition.get("variable") or variable)
            expected = condition.get("value")
            if self._matches(operator, value, expected):
                return edge
        return default_edge

    def _matches(self, operator: str | None, value: Any, expected: Any) -> bool:
        text_value = "" if value is None else str(value)
        text_expected = "" if expected is None else str(expected)
        if operator == "equals":
            return text_value.strip().lower() == text_expected.strip().lower()
        if operator == "contains":
            return text_expected.lower() in text_value.lower()
        if operator == "regex":
            return bool(re.search(text_expected, text_value, re.IGNORECASE))
        if operator in {"greater_than", "less_than"}:
            numeric_value = self._extract_number(text_value)
            try:
                numeric_expected = float(expected)
            except (TypeError, ValueError):
                return False
            return numeric_value > numeric_expected if operator == "greater_than" else numeric_value < numeric_expected
        return False

    def _extract_number(self, value: str) -> float:
        match = re.search(r"\d+(?:\.\d+)?", value)
        return float(match.group(0)) if match else 0.0

    def _step(
        self,
        step_number: int,
        node: Node,
        user_input: str | None,
        output: str | None,
        action: dict[str, Any] | None,
        next_node_id: str | None,
        notes: str | None,
    ) -> SimulationStep:
        return SimulationStep(
            step_number=step_number,
            node_id=node.id,
            node_type=node.type.value,
            input=user_input,
            output=output,
            action=action,
            next_node_id=next_node_id,
            notes=notes,
        )

    def _result(
        self,
        status: str,
        trace: list[SimulationStep],
        variables: dict[str, Any],
        actions: list[dict[str, Any]],
        bot_messages: list[str],
        warnings: list[str],
    ) -> SimulationResult:
        return SimulationResult(status=status, trace=trace, variables=variables, actions=actions, bot_messages=bot_messages, warnings=warnings)
