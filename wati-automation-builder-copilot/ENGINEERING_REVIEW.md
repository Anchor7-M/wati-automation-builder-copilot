# Engineering Review

## 1. Executive Summary

This is a focused MVP for an AI-assisted Wati automation builder. It converts plain English prompts into Wati-style chatbot flows, validates the generated graph, explains the automation, suggests test cases, and runs mock simulations before a human would consider going live. The prototype is intentionally backend-first and runs fully without an OpenAI API key.

## 2. Smart Design Decisions

- Schema-first flow model: `Flow`, `Node`, `Edge`, review issues, and simulation results are typed with Pydantic.
- Wati-style node vocabulary: the model uses `trigger`, `send_message`, `ask_question`, `condition`, `api_call`, `assign_team`, `wait`, and `end`.
- Backend-first architecture: generation, validation, explanation, test generation, and simulation are separate modules.
- Deterministic local generator: the demo is reliable without external LLM availability.
- Optional OpenAI path: LLM generation is possible, but missing config or invalid output falls back to local logic.
- Validation before mock go-live: graph integrity and risky production assumptions are reviewed before simulation.
- Mock simulation: API nodes log actions and never call real external endpoints.
- Suggested test cases: branch-aware cases help a reviewer quickly exercise expected paths.
- In-memory storage: keeps the scope aligned with a 4-5 hour take-home.
- React Flow visualization: useful presentation layer, while backend graph logic remains the source of truth.

## 3. Thoroughness / Quality Mindset

The implementation checks flow integrity, fallback handling, broken edges, reachability, condition shape, placeholder API URLs, unknown teams, sensitive-looking questions, cycles, and invalid wait durations. The simulator includes a `max_steps` guard, handles malformed numeric input safely, records virtual waits, and avoids real network calls. Tests cover happy paths and failure paths, and final hygiene checks cover generated artifacts, local paths, and secret-looking values.

## 4. Edge Cases Covered

| Area | Edge case | How it is handled | Why it matters |
| --- | --- | --- | --- |
| API | Empty prompt | Request validation returns a clean 422 error | Avoids generating nonsense flows |
| Generator | Ambiguous prompt | Creates conservative Support handoff | Safer than inventing business logic |
| Simulation | Buyer/seller uppercase or unclear input | Matching is case-insensitive; unclear input uses fallback | Real users type varied answers |
| Simulation | Seller path | Sends help article and ends | Confirms alternate branch works |
| Simulation | Fallback path | Sends clarification fallback | Prevents silent path failure |
| Simulation | Pricing >100 | Assigns Enterprise Sales | Validates high-value routing |
| Simulation | Pricing <=100 | Sends pricing page | Validates default path |
| Simulation | Pricing malformed input | Does not crash; falls back safely | User input can be non-numeric |
| Simulation | Refund approved | Mock response sends confirmation | Exercises API-conditioned branch |
| Simulation | Refund pending/denied | Assigns Support | Handles unresolved refund state |
| Validator | API placeholder URL | Emits warning | Prevents fake endpoints from looking production-ready |
| Simulation | Missing user input | Returns `waiting_for_user` | Models chatbot pause behavior |
| Validator | Missing trigger | Emits error | Flow needs one entry point |
| Validator | Duplicate node IDs | Emits error | Prevents ambiguous graph execution |
| Validator | Broken edge target | Emits error | Catches invalid graph references |
| Validator | Condition without fallback | Emits warning | Avoids unmatched user paths |
| Validator | Unsupported operator | Emits error | Keeps runtime semantics predictable |
| Validator | Invalid numeric threshold | Emits error | Avoids simulator/runtime surprises |
| Simulation | Wait node | Logs virtual wait without sleeping | Demo remains fast and deterministic |
| Simulation | Cycle/max_steps | Stops when max steps are exceeded | Prevents infinite loops |
| Validator | Unknown team | Emits warning | Routing names must match configured teams |
| Validator | Sensitive-looking field | Emits warning | Flags privacy-sensitive collection |
| Frontend | Backend unavailable | Shows human-readable error state | Demo failure is understandable |
| Hygiene | Local paths/secrets | Scanned and cleaned | Keeps submission professional |

## 5. Efficiency Gains

- Prompt-to-flow generation reduces manual flow drafting time.
- Deterministic generation avoids waiting on external LLM/API availability.
- Validation catches broken or risky paths before go-live.
- Simulation allows branch testing without Wati setup.
- Suggested test cases reduce manual QA planning.
- Clear backend module boundaries made Codex-assisted implementation and review faster.

## 6. Real-World Considerations

Real users often provide ambiguous instructions, so conservative fallback behavior is important. Production flows need default routes because user input is often missing or malformed. API nodes in a demo should never silently hit real endpoints, and placeholder URLs should be flagged. Team names must match configured routing teams. LLM output can be invalid, so schema validation and deterministic fallback are necessary. The prototype avoids secrets, paid API requirements, and fake production claims.

## 7. What Was Intentionally Not Built

- No database
- No authentication
- No real Wati API integration
- No drag-and-drop editor
- No deployment pipeline
- No production observability stack

These were intentionally avoided to respect the take-home scope and keep the demo complete rather than broad and unfinished.

## 8. Verification Performed

Commands run during the final hardening pass:

```bash
python -m pip install -r requirements.txt
pytest -q
npm install
npm run build
make test
```

Additional checks:

- Repo hygiene scan for generated logs, env files, build output, dependency folders, and caches.
- Local path scan for machine-specific paths.
- Secret-looking value scan for committed credentials.

## 9. Remaining Trade-offs And V2

- Better LLM schema enforcement and structured repair prompts.
- Real Wati import/export after explicit user approval.
- Persisted flows and version history.
- Editable nodes after generation.
- Team/config management instead of hard-coded known teams.
- More complex branching and variable transformations.
- User approval workflow before publish.
- Observability and audit logs for production operations.
