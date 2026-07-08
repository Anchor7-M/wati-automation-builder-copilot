# Demo Script

## 0:00-0:30: Problem And UI Overview

"This is Wati Automation Builder Copilot. The goal is to turn a plain-English automation request into a Wati-style chatbot flow that a human can review before going live. The left side is the prompt, the middle is the generated graph, the right side explains and reviews the flow, and the bottom runs mock conversations."

## 0:30-1:30: Generate Buyer/Seller Flow

"I will start with the buyer/seller routing prompt. When I click Generate Flow, the frontend calls the FastAPI backend. The local deterministic generator extracts the buyer/seller intent and creates trigger, question, condition, message, team assignment, and end nodes."

## 1:30-2:15: Show JSON, Explanation, Validation Review

"The JSON tab shows the concrete flow artifact with nodes and edges. The explanation describes the trigger, the collected `contact_type` variable, and the buyer, seller, and fallback branches. The review panel shows whether the flow has broken edges, missing fallbacks, invalid question nodes, or other risks."

## 2:15-3:00: Run Buyer, Seller, And Fallback Simulations

"Now I will run the buyer path. The simulator starts at the trigger, asks the question, consumes `buyer`, sends a confirmation, assigns Sales, and reaches an end node. Then I will switch to seller and fallback test cases. The seller path sends the help article, and unclear input takes the fallback branch instead of failing silently."

## 3:00-4:00: Generate Refund API Flow

"Next I will generate the refund workflow. It asks for an order ID, logs a mock refund status API action, branches on the mock `refund_status`, confirms approved refunds, and assigns Support otherwise. The review warns that the API URL uses `api.example.com`, so it must be replaced before production."

## 4:00-4:45: Architecture And Code Walkthrough

"The backend modules are intentionally separated. `generator.py` creates the flow, `validator.py` reviews graph correctness and risk, `explainer.py` creates plain-English summaries, `test_case_generator.py` suggests demo paths, and `simulator.py` executes the graph in memory. `openai_generator.py` is optional and only runs when OpenAI environment variables are configured."

## 4:45-5:00: Trade-offs And V2

"The MVP uses in-memory storage and deterministic intent patterns so it is reliable for a take-home demo. V2 would add persistent storage, editable nodes, richer LLM-assisted repair, guarded Wati export, authentication, audit logs, and team-specific configuration."
