from __future__ import annotations

import re
from typing import Any

from .models import Edge, Flow, Node, NodeType, Position


class LocalFlowGenerator:
    """Deterministic generator that uses lightweight intent extraction."""

    def generate(self, prompt: str) -> Flow:
        normalized = prompt.lower()
        if self._is_refund(normalized):
            return self._refund_flow(prompt)
        if self._is_pricing(normalized):
            return self._pricing_flow(prompt)
        if self._is_buyer_seller(normalized):
            return self._buyer_seller_flow(prompt)
        return self._generic_flow(prompt)

    def _is_buyer_seller(self, text: str) -> bool:
        buyer_signal = re.search(r"\bbuyers?\b", text) or "buyer/seller" in text
        seller_signal = re.search(r"\bsellers?\b", text) or "buyer/seller" in text or "help article" in text
        return bool(buyer_signal and seller_signal)

    def _is_pricing(self, text: str) -> bool:
        pricing_words = {"pricing", "price", "plan", "plans"}
        return any(re.search(rf"\b{word}\b", text) for word in pricing_words) and (
            "company size" in text or "employee" in text or "enterprise" in text
        )

    def _is_refund(self, text: str) -> bool:
        return "refund" in text and ("order" in text or "order number" in text or "api" in text or "approved" in text)

    def _trigger_config(self, prompt: str, keyword: str | None = None) -> tuple[str, dict[str, Any]]:
        text = prompt.lower()
        if keyword or "keyword" in text or "asks about" in text or "asks for" in text:
            return "keyword_message", {"event": "message_received", "keyword": keyword or self._extract_keyword(text)}
        return "new_contact_message", {"event": "new_contact_message"}

    def _extract_keyword(self, text: str) -> str:
        for keyword in ["pricing", "refund", "support", "help"]:
            if keyword in text:
                return keyword
        return "message"

    def _add_wait_or_direct_edge(self, prompt: str, nodes: list[Node], edges: list[Edge], previous_id: str, next_id: str) -> None:
        match = re.search(r"(?:wait|after)\s+(\d+)\s+(minute|minutes|hour|hours)", prompt.lower())
        if not match:
            edges.append(Edge(id=f"e_{previous_id}_{next_id}", source=previous_id, target=next_id))
            return

        amount = int(match.group(1))
        unit = match.group(2)
        seconds = amount * 3600 if "hour" in unit else amount * 60
        wait_id = "wait_requested_delay"
        nodes.append(
            Node(
                id=wait_id,
                type=NodeType.wait,
                label=f"Wait {amount} {unit}",
                config={"duration_seconds": seconds},
                position=Position(x=320, y=500),
            )
        )
        edges.append(Edge(id=f"e_{previous_id}_{wait_id}", source=previous_id, target=wait_id, label="delay"))
        edges.append(Edge(id=f"e_{wait_id}_{next_id}", source=wait_id, target=next_id))

    def _buyer_seller_flow(self, prompt: str) -> Flow:
        trigger_type, trigger_config = self._trigger_config(prompt)
        nodes = [
            Node(id="trigger_new_contact", type=NodeType.trigger, label="New contact message", config=trigger_config, position=Position(x=0, y=120)),
            Node(
                id="ask_contact_type",
                type=NodeType.ask_question,
                label="Ask buyer or seller",
                config={
                    "message": "Are you a buyer or a seller?",
                    "variable": "contact_type",
                    "options": ["buyer", "seller"],
                    "max_attempts": 1,
                },
                position=Position(x=260, y=120),
            ),
            Node(id="branch_contact_type", type=NodeType.condition, label="Route by contact type", config={"variable": "contact_type"}, position=Position(x=540, y=120)),
            Node(
                id="message_buyer",
                type=NodeType.send_message,
                label="Buyer confirmation",
                config={"message": "Thanks - I'll connect you with our sales team."},
                position=Position(x=820, y=0),
            ),
            Node(id="assign_sales", type=NodeType.assign_team, label="Assign Sales", config={"team": "Sales"}, position=Position(x=1080, y=0)),
            Node(
                id="message_seller",
                type=NodeType.send_message,
                label="Seller help article",
                config={"message": "Thanks - here is our seller help article: https://help.example.com/sellers"},
                position=Position(x=820, y=140),
            ),
            Node(
                id="message_fallback",
                type=NodeType.send_message,
                label="Unclear answer fallback",
                config={"message": "I could not tell if you are a buyer or seller. Please choose buyer or seller so our team can help."},
                position=Position(x=820, y=300),
            ),
            Node(id="end_buyer", type=NodeType.end, label="Buyer path complete", config={}, position=Position(x=1320, y=0)),
            Node(id="end_seller", type=NodeType.end, label="Seller path complete", config={}, position=Position(x=1080, y=140)),
            Node(id="end_fallback", type=NodeType.end, label="Fallback complete", config={}, position=Position(x=1080, y=300)),
        ]
        edges = [
            Edge(id="e_trigger_ask", source="trigger_new_contact", target="ask_contact_type"),
            Edge(id="e_ask_branch", source="ask_contact_type", target="branch_contact_type"),
            Edge(id="e_branch_buyer", source="branch_contact_type", target="message_buyer", label="buyer", condition={"operator": "equals", "variable": "contact_type", "value": "buyer"}),
            Edge(id="e_buyer_assign", source="message_buyer", target="assign_sales"),
            Edge(id="e_assign_end", source="assign_sales", target="end_buyer"),
            Edge(id="e_branch_seller", source="branch_contact_type", target="message_seller", label="seller", condition={"operator": "equals", "variable": "contact_type", "value": "seller"}),
            Edge(id="e_seller_end", source="message_seller", target="end_seller"),
            Edge(id="e_branch_fallback", source="branch_contact_type", target="message_fallback", label="fallback", condition={"operator": "default"}),
            Edge(id="e_fallback_end", source="message_fallback", target="end_fallback"),
        ]
        return Flow(name="Buyer / Seller Routing", source_prompt=prompt, trigger_type=trigger_type, nodes=nodes, edges=edges)

    def _pricing_flow(self, prompt: str) -> Flow:
        trigger_type, trigger_config = self._trigger_config(prompt, "pricing")
        nodes = [
            Node(id="trigger_pricing", type=NodeType.trigger, label="Pricing keyword", config=trigger_config, position=Position(x=0, y=100)),
            Node(
                id="ask_company_size",
                type=NodeType.ask_question,
                label="Ask company size",
                config={"message": "How many employees are at your company?", "variable": "company_size", "free_text_allowed": True},
                position=Position(x=260, y=100),
            ),
            Node(id="branch_company_size", type=NodeType.condition, label="Enterprise qualification", config={"variable": "company_size"}, position=Position(x=540, y=100)),
            Node(id="message_enterprise", type=NodeType.send_message, label="Enterprise handoff message", config={"message": "Thanks - I'll connect you with Enterprise Sales."}, position=Position(x=820, y=0)),
            Node(id="assign_enterprise_sales", type=NodeType.assign_team, label="Assign Enterprise Sales", config={"team": "Enterprise Sales"}, position=Position(x=1100, y=0)),
            Node(id="message_pricing_page", type=NodeType.send_message, label="Send pricing page", config={"message": "Thanks - you can review our pricing page here: https://example.com/pricing"}, position=Position(x=820, y=180)),
            Node(id="end_enterprise", type=NodeType.end, label="Enterprise path complete", config={}, position=Position(x=1380, y=0)),
            Node(id="end_pricing", type=NodeType.end, label="Pricing page path complete", config={}, position=Position(x=1100, y=180)),
        ]
        edges = [
            Edge(id="e_trigger_ask_size", source="trigger_pricing", target="ask_company_size"),
            Edge(id="e_ask_size_branch", source="ask_company_size", target="branch_company_size"),
            Edge(id="e_branch_enterprise", source="branch_company_size", target="message_enterprise", label=">100", condition={"operator": "greater_than", "variable": "company_size", "value": 100}),
            Edge(id="e_enterprise_assign", source="message_enterprise", target="assign_enterprise_sales"),
            Edge(id="e_enterprise_end", source="assign_enterprise_sales", target="end_enterprise"),
            Edge(id="e_branch_pricing", source="branch_company_size", target="message_pricing_page", label="default", condition={"operator": "default"}),
            Edge(id="e_pricing_end", source="message_pricing_page", target="end_pricing"),
        ]
        return Flow(name="Pricing Qualification", source_prompt=prompt, trigger_type=trigger_type, nodes=nodes, edges=edges)

    def _refund_flow(self, prompt: str) -> Flow:
        trigger_type, trigger_config = self._trigger_config(prompt, "refund")
        nodes = [
            Node(id="trigger_refund", type=NodeType.trigger, label="Refund keyword", config=trigger_config, position=Position(x=0, y=120)),
            Node(
                id="ask_order_id",
                type=NodeType.ask_question,
                label="Ask order ID",
                config={"message": "Please share your order ID so I can check the refund status.", "variable": "order_id", "free_text_allowed": True},
                position=Position(x=260, y=120),
            ),
            Node(
                id="call_refund_status",
                type=NodeType.api_call,
                label="Check refund status API",
                config={
                    "method": "GET",
                    "url": "https://api.example.com/refunds/{order_id}",
                    "timeout_seconds": 10,
                    "mock_response_variable": "refund_status",
                    "default_mock_response": "pending",
                },
                position=Position(x=540, y=120),
            ),
            Node(id="branch_refund_status", type=NodeType.condition, label="Refund approved?", config={"variable": "refund_status"}, position=Position(x=820, y=120)),
            Node(id="message_refund_approved", type=NodeType.send_message, label="Approved confirmation", config={"message": "Good news - your refund has been approved and is being processed."}, position=Position(x=1100, y=20)),
            Node(id="assign_support", type=NodeType.assign_team, label="Assign Support", config={"team": "Support"}, position=Position(x=1100, y=220)),
            Node(id="end_approved", type=NodeType.end, label="Approved path complete", config={}, position=Position(x=1380, y=20)),
            Node(id="end_support", type=NodeType.end, label="Support path complete", config={}, position=Position(x=1380, y=220)),
        ]
        edges = [
            Edge(id="e_trigger_order", source="trigger_refund", target="ask_order_id"),
            Edge(id="e_order_api", source="ask_order_id", target="call_refund_status"),
            Edge(id="e_api_branch", source="call_refund_status", target="branch_refund_status"),
            Edge(id="e_branch_approved", source="branch_refund_status", target="message_refund_approved", label="approved", condition={"operator": "equals", "variable": "refund_status", "value": "approved"}),
            Edge(id="e_approved_end", source="message_refund_approved", target="end_approved"),
            Edge(id="e_branch_support", source="branch_refund_status", target="assign_support", label="fallback", condition={"operator": "default"}),
            Edge(id="e_support_end", source="assign_support", target="end_support"),
        ]
        return Flow(name="Refund Status Workflow", source_prompt=prompt, trigger_type=trigger_type, nodes=nodes, edges=edges)

    def _generic_flow(self, prompt: str) -> Flow:
        trigger_type, trigger_config = self._trigger_config(prompt)
        nodes = [
            Node(id="trigger_generic", type=NodeType.trigger, label="New contact message", config=trigger_config, position=Position(x=0, y=100)),
            Node(id="message_acknowledge", type=NodeType.send_message, label="Acknowledge request", config={"message": "Thanks for reaching out. I can help collect a few details before a teammate joins."}, position=Position(x=260, y=100)),
            Node(id="ask_details", type=NodeType.ask_question, label="Ask for details", config={"message": "Can you share a little more detail about what you need?", "variable": "request_details", "free_text_allowed": True}, position=Position(x=540, y=100)),
            Node(id="assign_support", type=NodeType.assign_team, label="Assign Support", config={"team": "Support"}, position=Position(x=820, y=100)),
            Node(id="end_generic", type=NodeType.end, label="Support handoff complete", config={}, position=Position(x=1100, y=100)),
        ]
        edges = [
            Edge(id="e_trigger_ack", source="trigger_generic", target="message_acknowledge"),
            Edge(id="e_ack_details", source="message_acknowledge", target="ask_details"),
        ]
        self._add_wait_or_direct_edge(prompt, nodes, edges, "ask_details", "assign_support")
        edges.append(Edge(id="e_support_end", source="assign_support", target="end_generic"))
        return Flow(name="Support Handoff", source_prompt=prompt, trigger_type=trigger_type, nodes=nodes, edges=edges)
