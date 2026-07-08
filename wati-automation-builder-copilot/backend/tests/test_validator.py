from app.generator import LocalFlowGenerator
from app.models import Edge, Flow, Node, NodeType
from app.validator import FlowValidator


def test_refund_validation_warns_about_placeholder_api() -> None:
    flow = LocalFlowGenerator().generate(
        "When a customer asks for a refund, ask for the order id, call our refund status API, then if approved send confirmation, otherwise assign to support."
    )

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "API_URL_PLACEHOLDER" and issue.severity.value == "warning" for issue in issues)


def test_validator_catches_missing_trigger() -> None:
    flow = Flow(
        name="Invalid",
        source_prompt="No trigger",
        trigger_type="none",
        nodes=[Node(id="end", type=NodeType.end, label="End")],
        edges=[],
    )

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "TRIGGER_COUNT" for issue in issues)


def test_validator_catches_duplicate_node_ids() -> None:
    flow = Flow(
        name="Invalid",
        source_prompt="Duplicate",
        trigger_type="new_contact_message",
        nodes=[
            Node(id="trigger", type=NodeType.trigger, label="Trigger"),
            Node(id="trigger", type=NodeType.end, label="End"),
        ],
        edges=[],
    )

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "DUPLICATE_NODE_ID" for issue in issues)


def test_validator_catches_broken_edge_target() -> None:
    flow = LocalFlowGenerator().generate("buyer seller")
    flow.edges.append(Edge(id="broken", source=flow.nodes[0].id, target="missing"))

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "EDGE_TARGET_MISSING" for issue in issues)


def test_validator_catches_unreachable_node() -> None:
    flow = LocalFlowGenerator().generate("buyer seller")
    flow.nodes.append(Node(id="orphan", type=NodeType.send_message, label="Orphan", config={"message": "Lost"}))

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "UNREACHABLE_NODE" for issue in issues)


def test_validator_catches_condition_without_fallback() -> None:
    flow = LocalFlowGenerator().generate("buyer seller")
    flow.edges = [edge for edge in flow.edges if edge.id != "e_branch_fallback"]

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "CONDITION_MISSING_FALLBACK" for issue in issues)


def test_validator_catches_condition_edge_without_condition() -> None:
    flow = LocalFlowGenerator().generate("buyer seller")
    branch_edge = next(edge for edge in flow.edges if edge.id == "e_branch_buyer")
    branch_edge.condition = None

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "CONDITION_EDGE_MISSING" for issue in issues)


def test_validator_catches_unsupported_condition_operator() -> None:
    flow = LocalFlowGenerator().generate("buyer seller")
    branch_edge = next(edge for edge in flow.edges if edge.id == "e_branch_buyer")
    branch_edge.condition["operator"] = "starts_with"

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "CONDITION_OPERATOR_UNSUPPORTED" for issue in issues)


def test_validator_catches_invalid_numeric_condition_value() -> None:
    flow = LocalFlowGenerator().generate(
        "When someone asks about pricing, ask their company size. If they have more than 100 employees assign to enterprise sales, otherwise send the pricing page."
    )
    enterprise_edge = next(edge for edge in flow.edges if edge.id == "e_branch_enterprise")
    enterprise_edge.condition["value"] = "many"

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "CONDITION_NUMERIC_VALUE_INVALID" for issue in issues)


def test_validator_catches_invalid_wait_duration() -> None:
    flow = LocalFlowGenerator().generate("wait 1 hour before support")
    wait_node = next(node for node in flow.nodes if node.type == NodeType.wait)
    wait_node.config["duration_seconds"] = 0

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "WAIT_DURATION_INVALID" for issue in issues)


def test_validator_warns_on_unknown_team() -> None:
    flow = LocalFlowGenerator().generate("buyer seller")
    team_node = next(node for node in flow.nodes if node.type == NodeType.assign_team)
    team_node.config["team"] = "Growth"

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "UNKNOWN_TEAM" for issue in issues)


def test_validator_catches_question_without_variable() -> None:
    flow = LocalFlowGenerator().generate("buyer seller")
    ask_node = next(node for node in flow.nodes if node.type == NodeType.ask_question)
    ask_node.config.pop("variable")

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "ASK_QUESTION_INCOMPLETE" for issue in issues)


def test_validator_warns_on_sensitive_info_collection() -> None:
    flow = LocalFlowGenerator().generate("collect details")
    ask_node = next(node for node in flow.nodes if node.type == NodeType.ask_question)
    ask_node.config["message"] = "What is your credit card number?"

    issues = FlowValidator().validate(flow)

    assert any(issue.code == "SENSITIVE_INFO" for issue in issues)
