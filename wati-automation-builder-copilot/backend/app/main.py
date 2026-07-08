from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .examples import EXAMPLE_PROMPTS
from .explainer import FlowExplainer
from .models import Flow, GenerateFlowRequest, GenerateFlowResponse, SimulationRequest
from .openai_generator import OpenAIFlowGenerator
from .store import store
from .test_case_generator import TestCaseGenerator
from .validator import FlowValidator
from .simulator import FlowSimulator
from .logging_config import configure_logging

configure_logging()

app = FastAPI(title="Wati Automation Builder Copilot", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

generator = OpenAIFlowGenerator()
validator = FlowValidator()
explainer = FlowExplainer()
simulator = FlowSimulator()
test_case_generator = TestCaseGenerator()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "generator": "openai" if generator.is_enabled() else "local"}


@app.get("/api/examples")
def examples() -> list[dict[str, str]]:
    return EXAMPLE_PROMPTS


@app.post("/api/flows/generate", response_model=GenerateFlowResponse)
def generate_flow(request: GenerateFlowRequest) -> GenerateFlowResponse:
    flow, generation_warnings = generator.generate(request.prompt)
    review = validator.validate(flow)
    review.extend(generation_warnings)
    if flow.name == "Support Handoff":
        from .models import IssueSeverity, ValidationIssue

        review.append(
            ValidationIssue(
                severity=IssueSeverity.warning,
                code="AMBIGUOUS_PROMPT",
                node_id=None,
                message="Prompt was ambiguous; generated a conservative support handoff flow.",
                suggestion="Add routing conditions, teams, or outcomes for a more specific automation.",
            )
        )
    store.save(flow)
    return GenerateFlowResponse(
        flow=flow,
        explanation=explainer.explain(flow, review),
        review=review,
        suggested_test_cases=test_case_generator.generate(flow),
    )


@app.get("/api/flows/{flow_id}", response_model=Flow)
def get_flow(flow_id: str) -> Flow:
    flow = store.get(flow_id)
    if not flow:
        raise HTTPException(status_code=404, detail="Flow not found")
    return flow


@app.post("/api/flows/{flow_id}/validate")
def validate_stored_flow(flow_id: str) -> list[dict]:
    flow = store.get(flow_id)
    if not flow:
        raise HTTPException(status_code=404, detail="Flow not found")
    return [issue.model_dump() for issue in validator.validate(flow)]


@app.post("/api/flows/validate")
def validate_raw_flow(flow: Flow) -> list[dict]:
    return [issue.model_dump() for issue in validator.validate(flow)]


@app.post("/api/flows/{flow_id}/simulate")
def simulate_flow(flow_id: str, request: SimulationRequest):
    flow = store.get(flow_id)
    if not flow:
        raise HTTPException(status_code=404, detail="Flow not found")
    return simulator.simulate(flow, request)
