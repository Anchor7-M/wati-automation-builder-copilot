from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class NodeType(str, Enum):
    trigger = "trigger"
    send_message = "send_message"
    ask_question = "ask_question"
    condition = "condition"
    api_call = "api_call"
    assign_team = "assign_team"
    wait = "wait"
    end = "end"


class IssueSeverity(str, Enum):
    info = "info"
    warning = "warning"
    error = "error"


class Position(BaseModel):
    x: float
    y: float


class Node(BaseModel):
    id: str
    type: NodeType
    label: str
    config: dict[str, Any] = Field(default_factory=dict)
    position: Position | None = None


class Edge(BaseModel):
    id: str
    source: str
    target: str
    label: str | None = None
    condition: dict[str, Any] | None = None


class Flow(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    version: int = 1
    source_prompt: str
    trigger_type: str
    nodes: list[Node]
    edges: list[Edge]
    variables: dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ValidationIssue(BaseModel):
    severity: IssueSeverity
    code: str
    node_id: str | None = None
    message: str
    suggestion: str


class SimulationRequest(BaseModel):
    user_messages: list[str] = Field(default_factory=list)
    mock_api_results: dict[str, Any] | None = None
    max_steps: int = Field(default=50, ge=1, le=500)


class SimulationStep(BaseModel):
    step_number: int
    node_id: str
    node_type: str
    input: str | None = None
    output: str | None = None
    action: dict[str, Any] | None = None
    next_node_id: str | None = None
    notes: str | None = None


class SimulationResult(BaseModel):
    status: Literal["completed", "waiting_for_user", "stopped_with_error", "max_steps_exceeded"]
    trace: list[SimulationStep]
    variables: dict[str, Any]
    actions: list[dict[str, Any]]
    bot_messages: list[str]
    warnings: list[str]


class GenerateFlowRequest(BaseModel):
    prompt: str = Field(min_length=1)

    @field_validator("prompt")
    @classmethod
    def prompt_must_not_be_blank(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Prompt must not be empty.")
        return normalized


class GenerateFlowResponse(BaseModel):
    flow: Flow
    explanation: str
    review: list[ValidationIssue]
    suggested_test_cases: list[dict[str, Any]]
