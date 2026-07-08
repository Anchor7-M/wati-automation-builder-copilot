from __future__ import annotations

from typing import Any

from .models import Flow, NodeType


class TestCaseGenerator:
    def generate(self, flow: Flow) -> list[dict[str, Any]]:
        name = flow.name.lower()
        if "buyer" in name:
            return [
                {"name": "Buyer path", "user_messages": ["buyer"], "expected": "assigned to Sales"},
                {"name": "Seller path", "user_messages": ["seller"], "expected": "help article sent"},
                {"name": "Fallback path", "user_messages": ["not sure"], "expected": "fallback message"},
            ]
        if "pricing" in name:
            return [
                {"name": "Enterprise path", "user_messages": ["150"], "expected": "assigned to Enterprise Sales"},
                {"name": "Pricing page path", "user_messages": ["25"], "expected": "pricing page sent"},
            ]
        if "refund" in name:
            return [
                {"name": "Approved refund path", "user_messages": ["ORDER-123"], "mock_api_results": {"refund_status": "approved"}, "expected": "approval confirmation sent"},
                {"name": "Support fallback path", "user_messages": ["ORDER-404"], "mock_api_results": {"refund_status": "pending"}, "expected": "assigned to Support"},
            ]

        ask_nodes = [node for node in flow.nodes if node.type == NodeType.ask_question]
        return [
            {"name": "Support handoff path", "user_messages": ["I need help with my account"], "expected": "assigned to Support"},
            {"name": "Waiting for details", "user_messages": [], "expected": "bot waits for user input" if ask_nodes else "flow completes"},
        ]
