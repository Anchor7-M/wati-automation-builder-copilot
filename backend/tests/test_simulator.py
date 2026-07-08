from app.generator import LocalFlowGenerator
from app.models import Edge, Node, NodeType, SimulationRequest
from app.simulator import FlowSimulator


PROMPT = "When a new contact messages us, ask if they are a buyer or seller, then route buyers to sales and send sellers our help article."


def test_simulator_completes_buyer_path_and_logs_sales_assignment() -> None:
    flow = LocalFlowGenerator().generate(PROMPT)
    result = FlowSimulator().simulate(flow, SimulationRequest(user_messages=["buyer"]))

    assert result.status == "completed"
    assert {"type": "assign_team", "team": "Sales", "node_id": "assign_sales"} in result.actions
    assert any(step.output == "Assigned conversation to Sales." for step in result.trace)


def test_simulator_completes_seller_path_and_sends_help_article() -> None:
    flow = LocalFlowGenerator().generate(PROMPT)
    result = FlowSimulator().simulate(flow, SimulationRequest(user_messages=["seller"]))

    assert result.status == "completed"
    assert any("help article" in message for message in result.bot_messages)


def test_simulator_unclear_input_follows_fallback_safely() -> None:
    flow = LocalFlowGenerator().generate(PROMPT)
    result = FlowSimulator().simulate(flow, SimulationRequest(user_messages=["not sure"]))

    assert result.status == "completed"
    assert any("could not tell" in message.lower() for message in result.bot_messages)


def test_simulator_waits_for_user_if_question_has_no_input() -> None:
    flow = LocalFlowGenerator().generate(PROMPT)
    result = FlowSimulator().simulate(flow, SimulationRequest(user_messages=[]))

    assert result.status == "waiting_for_user"
    assert any("buyer or a seller" in message for message in result.bot_messages)


def test_simulator_handles_bad_numeric_condition_without_crashing() -> None:
    flow = LocalFlowGenerator().generate(
        "When someone asks about pricing, ask their company size. If they have more than 100 employees assign to enterprise sales, otherwise send the pricing page."
    )
    enterprise_edge = next(edge for edge in flow.edges if edge.id == "e_branch_enterprise")
    enterprise_edge.condition["value"] = "many"

    result = FlowSimulator().simulate(flow, SimulationRequest(user_messages=["150"]))

    assert result.status == "completed"
    assert any("pricing page" in message for message in result.bot_messages)


def test_simulator_pricing_150_routes_to_enterprise_sales() -> None:
    flow = LocalFlowGenerator().generate(
        "When someone asks about pricing, ask their company size. If they have more than 100 employees assign to enterprise sales, otherwise send the pricing page."
    )

    result = FlowSimulator().simulate(flow, SimulationRequest(user_messages=["150"]))

    assert result.status == "completed"
    assert any(action.get("team") == "Enterprise Sales" for action in result.actions)


def test_simulator_pricing_50_routes_to_pricing_page() -> None:
    flow = LocalFlowGenerator().generate(
        "When someone asks about pricing, ask their company size. If they have more than 100 employees assign to enterprise sales, otherwise send the pricing page."
    )

    result = FlowSimulator().simulate(flow, SimulationRequest(user_messages=["50"]))

    assert result.status == "completed"
    assert any("pricing page" in message for message in result.bot_messages)


def test_simulator_refund_approved_mock_sends_confirmation() -> None:
    flow = LocalFlowGenerator().generate(
        "When a customer asks for a refund, ask for the order id, call our refund status API, then if approved send confirmation, otherwise assign to support."
    )

    result = FlowSimulator().simulate(flow, SimulationRequest(user_messages=["ORDER-1"], mock_api_results={"refund_status": "approved"}))

    assert result.status == "completed"
    assert any("approved" in message.lower() for message in result.bot_messages)
    assert any(step.output == "Mock API call recorded; no real network request was made." for step in result.trace)


def test_simulator_refund_pending_mock_assigns_support() -> None:
    flow = LocalFlowGenerator().generate(
        "When a customer asks for a refund, ask for the order id, call our refund status API, then if approved send confirmation, otherwise assign to support."
    )

    result = FlowSimulator().simulate(flow, SimulationRequest(user_messages=["ORDER-2"], mock_api_results={"refund_status": "pending"}))

    assert result.status == "completed"
    assert any(action.get("team") == "Support" for action in result.actions)


def test_simulator_wait_node_is_virtual() -> None:
    flow = LocalFlowGenerator().generate("When someone messages us, ask for details, after 30 minutes assign to support.")

    result = FlowSimulator().simulate(flow, SimulationRequest(user_messages=["details"]))

    assert result.status == "completed"
    assert any(action.get("type") == "wait" and action.get("duration_seconds") == 1800 for action in result.actions)
    assert any(step.output == "Virtual wait: 1800 seconds." for step in result.trace)


def test_simulator_max_steps_prevents_infinite_loop() -> None:
    flow = LocalFlowGenerator().generate("Help people.")
    flow.nodes = [
        Node(id="trigger", type=NodeType.trigger, label="Trigger"),
        Node(id="loop", type=NodeType.send_message, label="Loop", config={"message": "loop"}),
    ]
    flow.edges = [
        Edge(id="e_trigger_loop", source="trigger", target="loop"),
        Edge(id="e_loop_loop", source="loop", target="loop"),
    ]

    result = FlowSimulator().simulate(flow, SimulationRequest(max_steps=3))

    assert result.status == "max_steps_exceeded"
