from __future__ import annotations

from collections import defaultdict, deque
from typing import Any

from .models import Flow, IssueSeverity, Node, NodeType, ValidationIssue


KNOWN_TEAMS = {"Sales", "Support", "Enterprise Sales"}
SENSITIVE_WORDS = {"phone", "email", "address", "payment", "credit card"}
SUPPORTED_CONDITION_OPERATORS = {"equals", "contains", "regex", "greater_than", "less_than", "default"}


class FlowValidator:
    def validate(self, flow: Flow) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        node_ids = [node.id for node in flow.nodes]
        edge_ids = [edge.id for edge in flow.edges]
        nodes_by_id = {node.id: node for node in flow.nodes}
        outgoing = defaultdict(list)
        incoming = defaultdict(list)

        self._check_duplicates("node", node_ids, issues)
        self._check_duplicates("edge", edge_ids, issues)

        for edge in flow.edges:
            if edge.source not in nodes_by_id:
                issues.append(self._issue("error", "EDGE_SOURCE_MISSING", None, f"Edge {edge.id} points from missing source {edge.source}.", "Update the edge source to an existing node."))
            if edge.target not in nodes_by_id:
                issues.append(self._issue("error", "EDGE_TARGET_MISSING", None, f"Edge {edge.id} points to missing target {edge.target}.", "Update the edge target to an existing node."))
            outgoing[edge.source].append(edge)
            incoming[edge.target].append(edge)

        triggers = [node for node in flow.nodes if node.type == NodeType.trigger]
        if len(triggers) != 1:
            issues.append(self._issue("error", "TRIGGER_COUNT", None, "Flow must contain exactly one trigger node.", "Keep one clear entry point for the automation."))

        for node in flow.nodes:
            self._validate_node(node, outgoing[node.id], issues)

        if triggers:
            reachable = self._reachable_nodes(triggers[0].id, outgoing, nodes_by_id)
            for node in flow.nodes:
                if node.id not in reachable:
                    issues.append(self._issue("error", "UNREACHABLE_NODE", node.id, f"Node {node.label} is not reachable from the trigger.", "Connect it to the main path or remove it."))
            if not self._has_path_to_end(triggers[0].id, outgoing, nodes_by_id):
                issues.append(self._issue("error", "NO_PATH_TO_END", triggers[0].id, "No path from the trigger reaches an end node.", "Add an end node and connect at least one complete path to it."))

        self._check_cycles(flow, outgoing, nodes_by_id, issues)
        if not any(edge.condition and edge.condition.get("operator") == "default" for edge in flow.edges):
            issues.append(self._issue("warning", "NO_DEFAULT_ROUTE", None, "No fallback/default route exists for user inputs.", "Add a default edge from condition nodes so unclear inputs do not fail silently."))

        return issues

    def _validate_node(self, node: Node, outgoing_edges: list[Any], issues: list[ValidationIssue]) -> None:
        if node.type != NodeType.end and not outgoing_edges and not (node.type == NodeType.ask_question and node.config.get("waiting_for_user")):
            issues.append(self._issue("error", "MISSING_OUTGOING_EDGE", node.id, f"Node {node.label} has no outgoing edge.", "Connect the node to the next step or mark the question as waiting_for_user."))

        if node.type == NodeType.end and outgoing_edges:
            issues.append(self._issue("error", "END_HAS_OUTGOING_EDGE", node.id, f"End node {node.label} should not have outgoing edges.", "Remove outgoing edges from end nodes."))

        if node.type == NodeType.condition:
            if len(outgoing_edges) < 2:
                issues.append(self._issue("error", "CONDITION_BRANCH_COUNT", node.id, f"Condition node {node.label} needs at least two branches.", "Add another branch or a fallback route."))
            has_default = any(edge.condition and edge.condition.get("operator") == "default" for edge in outgoing_edges)
            if not has_default:
                issues.append(self._issue("warning", "CONDITION_MISSING_FALLBACK", node.id, f"Condition node {node.label} has no fallback path.", "Add a default edge for unclear or unmatched values."))
            self._validate_condition_edges(node, outgoing_edges, issues)

        if node.type == NodeType.ask_question:
            has_message = node.config.get("message") or node.config.get("prompt")
            has_variable = node.config.get("variable")
            has_answer_shape = node.config.get("options") or node.config.get("free_text_allowed") is True
            if not has_message or not has_variable or not has_answer_shape:
                issues.append(self._issue("error", "ASK_QUESTION_INCOMPLETE", node.id, f"Question node {node.label} is missing prompt, variable, or answer constraints.", "Define message, variable, and options or free_text_allowed=true."))
            text = f"{node.label} {node.config}".lower()
            if any(word in text for word in SENSITIVE_WORDS) and not node.config.get("privacy_note"):
                issues.append(self._issue("warning", "SENSITIVE_INFO", node.id, f"Question node {node.label} may collect sensitive information without explanation.", "Add a short privacy explanation before collecting sensitive data."))

        if node.type == NodeType.api_call:
            missing = [key for key in ["method", "url", "timeout_seconds"] if key not in node.config]
            if missing:
                issues.append(self._issue("error", "API_CALL_INCOMPLETE", node.id, f"API node {node.label} is missing {', '.join(missing)}.", "Define method, url, and timeout_seconds."))
            url = str(node.config.get("url", "")).lower()
            if "example.com" in url or "placeholder" in url:
                issues.append(self._issue("warning", "API_URL_PLACEHOLDER", node.id, f"API node {node.label} uses a placeholder URL.", "Replace the URL before production use."))

        if node.type == NodeType.wait:
            duration = node.config.get("duration_seconds")
            if not isinstance(duration, (int, float)) or duration <= 0:
                issues.append(self._issue("error", "WAIT_DURATION_INVALID", node.id, f"Wait node {node.label} needs a positive duration_seconds.", "Set duration_seconds to a positive number."))

        if node.type == NodeType.assign_team:
            team = node.config.get("team")
            if team not in KNOWN_TEAMS:
                issues.append(self._issue("warning", "UNKNOWN_TEAM", node.id, f"Team assignment uses unknown team {team}.", "Use Sales, Support, or Enterprise Sales, or add the team to the known list."))

    def _validate_condition_edges(self, node: Node, outgoing_edges: list[Any], issues: list[ValidationIssue]) -> None:
        for edge in outgoing_edges:
            if not edge.condition:
                issues.append(self._issue("error", "CONDITION_EDGE_MISSING", node.id, f"Condition edge {edge.id} has no condition.", "Add an operator such as equals, greater_than, or default."))
                continue

            operator = edge.condition.get("operator")
            if operator not in SUPPORTED_CONDITION_OPERATORS:
                issues.append(self._issue("error", "CONDITION_OPERATOR_UNSUPPORTED", node.id, f"Condition edge {edge.id} uses unsupported operator {operator}.", "Use equals, contains, regex, greater_than, less_than, or default."))
                continue

            if operator != "default" and edge.condition.get("value") is None:
                issues.append(self._issue("error", "CONDITION_VALUE_MISSING", node.id, f"Condition edge {edge.id} is missing a comparison value.", "Set a value for non-default condition branches."))

            if operator in {"greater_than", "less_than"}:
                try:
                    float(edge.condition.get("value"))
                except (TypeError, ValueError):
                    issues.append(self._issue("error", "CONDITION_NUMERIC_VALUE_INVALID", node.id, f"Condition edge {edge.id} needs a numeric comparison value.", "Use a number for greater_than or less_than branches."))

    def _check_duplicates(self, kind: str, values: list[str], issues: list[ValidationIssue]) -> None:
        seen: set[str] = set()
        for value in values:
            if value in seen:
                issues.append(self._issue("error", f"DUPLICATE_{kind.upper()}_ID", value, f"Duplicate {kind} id {value}.", f"Make every {kind} id unique."))
            seen.add(value)

    def _reachable_nodes(self, start: str, outgoing: dict[str, list[Any]], nodes_by_id: dict[str, Node]) -> set[str]:
        seen: set[str] = set()
        queue: deque[str] = deque([start])
        while queue:
            node_id = queue.popleft()
            if node_id in seen or node_id not in nodes_by_id:
                continue
            seen.add(node_id)
            for edge in outgoing[node_id]:
                queue.append(edge.target)
        return seen

    def _has_path_to_end(self, start: str, outgoing: dict[str, list[Any]], nodes_by_id: dict[str, Node]) -> bool:
        reachable = self._reachable_nodes(start, outgoing, nodes_by_id)
        return any(nodes_by_id[node_id].type == NodeType.end for node_id in reachable if node_id in nodes_by_id)

    def _check_cycles(self, flow: Flow, outgoing: dict[str, list[Any]], nodes_by_id: dict[str, Node], issues: list[ValidationIssue]) -> None:
        visiting: set[str] = set()
        visited: set[str] = set()

        def dfs(node_id: str, path: list[str]) -> None:
            if node_id in visiting:
                cycle_nodes = path[path.index(node_id) :] if node_id in path else [node_id]
                safe = any(nodes_by_id[item].config.get("max_attempts") or nodes_by_id[item].config.get("explicit_exit") for item in cycle_nodes if item in nodes_by_id)
                if not safe:
                    issues.append(self._issue("warning", "UNSAFE_CYCLE", node_id, "Flow contains a cycle without max_attempts or explicit exit.", "Add max_attempts or an exit edge so users cannot loop forever."))
                return
            if node_id in visited or node_id not in nodes_by_id:
                return
            visiting.add(node_id)
            for edge in outgoing[node_id]:
                dfs(edge.target, path + [edge.target])
            visiting.remove(node_id)
            visited.add(node_id)

        for node in flow.nodes:
            dfs(node.id, [node.id])

    def _issue(self, severity: str, code: str, node_id: str | None, message: str, suggestion: str) -> ValidationIssue:
        return ValidationIssue(severity=IssueSeverity(severity), code=code, node_id=node_id, message=message, suggestion=suggestion)
