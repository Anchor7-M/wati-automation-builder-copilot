from __future__ import annotations

from .models import Flow, NodeType, ValidationIssue


class FlowExplainer:
    def explain(self, flow: Flow, review: list[ValidationIssue]) -> str:
        trigger = next((node for node in flow.nodes if node.type == NodeType.trigger), None)
        questions = [node for node in flow.nodes if node.type == NodeType.ask_question]
        conditions = [node for node in flow.nodes if node.type == NodeType.condition]
        actions = [node for node in flow.nodes if node.type in {NodeType.send_message, NodeType.assign_team, NodeType.api_call, NodeType.wait}]
        variables = [node.config.get("variable") for node in questions if node.config.get("variable")]

        parts: list[str] = []
        if trigger:
            keyword = trigger.config.get("keyword")
            if keyword:
                parts.append(f"This automation starts when an incoming message matches the keyword \"{keyword}\".")
            else:
                parts.append("This automation starts when a new contact sends a message.")

        for question in questions:
            variable = question.config.get("variable")
            message = question.config.get("message") or question.config.get("prompt")
            parts.append(f"It asks \"{message}\" and stores the answer as {variable}.")

        for condition in conditions:
            branch_edges = [edge for edge in flow.edges if edge.source == condition.id]
            labels = ", ".join(edge.label or edge.condition.get("operator", "branch") for edge in branch_edges if edge.condition)
            variable = condition.config.get("variable", "the collected value")
            parts.append(f"It branches on {variable} with paths for {labels}.")

        for action in actions:
            if action.type == NodeType.send_message:
                parts.append(f"The bot can send: \"{action.config.get('message')}\"")
            elif action.type == NodeType.assign_team:
                parts.append(f"It can assign the conversation to {action.config.get('team')}.")
            elif action.type == NodeType.api_call:
                parts.append(f"It checks a mock API using {action.config.get('method')} {action.config.get('url')} and stores the response for later branching.")
            elif action.type == NodeType.wait:
                parts.append(f"It waits virtually for {action.config.get('duration_seconds')} seconds before continuing.")

        if variables:
            parts.append(f"Collected variables: {', '.join(variables)}.")

        warnings = [issue for issue in review if issue.severity.value == "warning"]
        if warnings:
            parts.append("Review warnings: " + " ".join(issue.message for issue in warnings))
        else:
            parts.append("The review did not find blocking issues.")

        if "support handoff" in flow.name.lower():
            parts.append("Because the prompt was ambiguous, the generator chose a conservative support handoff instead of guessing risky business logic.")

        return " ".join(parts)
