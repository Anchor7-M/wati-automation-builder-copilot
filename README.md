# Wati Automation Builder Copilot

A focused MVP for an AI-assisted Wati automation builder. A user describes a chatbot automation in plain English, and the app generates a Wati-style flow artifact with JSON, a React Flow graph, a plain-English explanation, validation/review issues, suggested test cases, and a mock conversation simulator.

The prototype runs fully without an OpenAI API key. Optional OpenAI generation is supported behind environment variables, but the deterministic local generator is the default path and is enough for the submitted demo.

## What It Supports

- Natural language prompt to Wati-style automation flow
- Structured JSON artifact with nodes and edges
- React Flow visualization
- Plain-English explanation
- Validation/review for broken or risky paths
- Suggested test cases from generated branches
- Mock simulation with no real Wati or external API calls
- Optional OpenAI generator with deterministic fallback

## Architecture

```text
User prompt
  |
  v
React + Vite UI ---- HTTP ---- FastAPI
                           |
                           +--> OpenAIFlowGenerator
                           |      +-- LocalFlowGenerator default
                           |      +-- Optional OpenAI path
                           |
                           +--> FlowValidator
                           +--> FlowExplainer
                           +--> TestCaseGenerator
                           +--> FlowSimulator
                           +--> In-memory FlowStore
```

Backend modules:

- `models.py`: Pydantic models for `Flow`, `Node`, `Edge`, validation issues, and simulation results.
- `generator.py`: deterministic pattern generator for buyer/seller, pricing, refund API, and generic support handoff flows.
- `openai_generator.py`: optional LLM path. Missing config or invalid output falls back to local generation.
- `validator.py`: graph integrity and risk checks.
- `explainer.py`: plain-English flow summaries.
- `simulator.py`: mock execution engine with virtual waits and mock API actions.
- `test_case_generator.py`: branch-aware suggested tests.

Frontend modules:

- `App.tsx`: prompt, generate flow, tabs, and simulation state.
- `FlowGraph.tsx`: React Flow visualization.
- `ReviewPanel.tsx`: explanation, review, tests, and JSON tabs.
- `SimulationPanel.tsx`: mock run controls and timeline output.
- `api.ts`: typed calls to the real backend API.

## Run Locally

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Windows activation:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

If the backend runs somewhere else, set `VITE_API_BASE_URL` before starting Vite.

## Run Tests And Build

Backend:

```bash
cd backend
pytest -q
```

Frontend:

```bash
cd frontend
npm run build
```

Makefile shortcuts:

```bash
make install-backend
make install-frontend
make backend
make frontend
make test
```

## Optional OpenAI Setup

The app does not require OpenAI for the demo.

```bash
cp .env.example .env
```

Set:

```text
USE_OPENAI=true
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=your_model_here
```

Restart the backend. If config is missing, parsing fails, or validation finds errors, the local deterministic generator is used instead.

## Demo Prompts

Buyer/seller:

```text
When a new contact messages us, ask if they are a buyer or seller, then route buyers to sales and send sellers our help article.
```

Pricing:

```text
When someone asks about pricing, ask their company size. If they have more than 100 employees assign to enterprise sales, otherwise send the pricing page.
```

Refund API:

```text
When a customer asks for a refund, ask for the order id, call our refund status API, then if approved send confirmation, otherwise assign to support.
```

Generic fallback with wait:

```text
When someone messages us, ask for details, after 30 minutes assign to support.
```

## Known Trade-offs

- In-memory storage only; flows disappear when the backend restarts.
- The local generator intentionally covers a few high-signal patterns instead of broad natural-language coverage.
- Validation catches common graph and configuration problems but does not prove business correctness.
- Simulation records mock API actions and never calls real external services.
- No auth, database, queues, deployment pipeline, or real Wati API integration.

## V2 Ideas

- Persist flows and add version history.
- Add a guarded Wati import/export flow.
- Add node editing after generation.
- Add tenant-specific team/config management.
- Strengthen LLM schema enforcement and repair suggestions.
- Add publish approval workflow, audit logs, and production observability.
