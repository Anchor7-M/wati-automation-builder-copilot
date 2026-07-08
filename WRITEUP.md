# Write-up

## Problem And MVP Scope

Wati users need a faster way to turn plain-English automation ideas into reviewable chatbot flows. This MVP focuses on the core backend loop: generate a Wati-style flow, explain it, validate risky paths, suggest tests, and simulate a mock conversation before publishing. It intentionally avoids auth, databases, queues, deployment, and real Wati API integration.

## Architecture And Key Design Decisions

The app uses FastAPI, Pydantic, and an in-memory store on the backend, plus Vite, React, TypeScript, and React Flow on the frontend. Flow generation defaults to a deterministic local generator so the demo works without secrets or external services. The generated artifact uses explicit `trigger`, `send_message`, `ask_question`, `condition`, `api_call`, `assign_team`, `wait`, and `end` nodes. Validation, explanation, test generation, and simulation are separate modules so each agentic capability can be reviewed independently.

## How I Used Codex / AI Agents

Codex was used to scaffold the FastAPI/React project. Codex implemented the initial flow schema, generator, validator, simulator, and tests based on a detailed human-written spec. Manual review focused on Wati node vocabulary, flow correctness, validation edge cases, and whether the demo stayed within MVP scope. AI was used as an implementation accelerator, not as an unchecked replacement for engineering judgment.

## What I Manually Reviewed

I reviewed the generated flows for the three required prompt patterns, checked that the JSON graph is concrete and runnable, verified that placeholder API URLs are flagged, and confirmed simulation never performs real external calls. I also reviewed tests for generation, validation, simulation, and the API contract.

## Trade-offs

The deterministic generator is reliable for the demo but not a broad natural-language system. The validator catches common graph mistakes but does not guarantee business correctness. In-memory storage keeps setup simple but is not durable. The frontend is intentionally simple and API-driven rather than a full flow editor.

## V2 Plan

Next steps would include persistent storage, editable graph nodes, user-approved Wati export, richer LLM-assisted generation and repair, tenant-specific team configuration, auth, audit logs, and a larger validation suite based on real Wati production constraints.
