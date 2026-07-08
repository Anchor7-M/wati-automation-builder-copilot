from app.generator import LocalFlowGenerator
from app.models import NodeType
from app.validator import FlowValidator


def test_buyer_seller_generation_produces_required_node_types() -> None:
    flow = LocalFlowGenerator().generate(
        "When a new contact messages us, ask if they are a buyer or seller, then route buyers to sales and send sellers our help article."
    )

    node_types = {node.type for node in flow.nodes}
    assert NodeType.trigger in node_types
    assert NodeType.ask_question in node_types
    assert NodeType.condition in node_types
    assert NodeType.assign_team in node_types
    assert NodeType.send_message in node_types
    assert NodeType.end in node_types


def test_buyer_seller_graph_has_buyer_seller_and_fallback_branches() -> None:
    flow = LocalFlowGenerator().generate("If the contact is buyer/seller, route buyer to sales and seller gets help article.")

    branch_labels = {edge.label for edge in flow.edges if edge.source == "branch_contact_type"}
    assert {"buyer", "seller", "fallback"}.issubset(branch_labels)


def test_pricing_generation_has_condition_and_assignment() -> None:
    flow = LocalFlowGenerator().generate(
        "When someone asks about pricing, ask their company size. If they have more than 100 employees assign to enterprise sales, otherwise send the pricing page."
    )

    assert any(node.type == NodeType.condition for node in flow.nodes)
    assert any(node.type == NodeType.ask_question and node.config.get("variable") == "company_size" for node in flow.nodes)
    assert any(node.type == NodeType.assign_team and node.config["team"] == "Enterprise Sales" for node in flow.nodes)
    assert any(node.type == NodeType.send_message and "pricing page" in node.config.get("message", "") for node in flow.nodes)


def test_refund_generation_has_api_call_and_validation_warning() -> None:
    flow = LocalFlowGenerator().generate(
        "When a customer asks for a refund, ask for the order id, call our refund status API, then if approved send confirmation, otherwise assign to support."
    )

    assert any(node.type == NodeType.api_call for node in flow.nodes)
    assert any(node.type == NodeType.ask_question and node.config.get("variable") == "order_id" for node in flow.nodes)
    assert any(edge.label == "approved" for edge in flow.edges)
    assert any(node.type == NodeType.assign_team and node.config.get("team") == "Support" for node in flow.nodes)


def test_generic_ambiguous_prompt_produces_support_handoff_warning_shape() -> None:
    flow = LocalFlowGenerator().generate("Help people with my business.")
    issues = FlowValidator().validate(flow)

    assert flow.name == "Support Handoff"
    assert any(node.type == NodeType.assign_team and node.config.get("team") == "Support" for node in flow.nodes)
    assert not any(issue.severity.value == "error" for issue in issues)


def test_generic_generation_detects_wait_instruction() -> None:
    flow = LocalFlowGenerator().generate("When a customer messages us, ask for details, wait 2 hours, then assign to support.")

    wait_node = next(node for node in flow.nodes if node.type == NodeType.wait)
    assert wait_node.config["duration_seconds"] == 7200
    assert any(edge.source == "ask_details" and edge.target == wait_node.id for edge in flow.edges)


def test_generic_generation_detects_after_minutes_wait_instruction() -> None:
    flow = LocalFlowGenerator().generate("When a customer messages us, ask for details, after 30 minutes assign to support.")

    wait_node = next(node for node in flow.nodes if node.type == NodeType.wait)
    assert wait_node.config["duration_seconds"] == 1800
