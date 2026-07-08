import type { ExamplePrompt, Flow, GenerateResponse, SimulationResult } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init
  });

  if (!response.ok) {
    const detail = await response.text();
    let message = detail;
    try {
      const parsed = JSON.parse(detail);
      message = Array.isArray(parsed.detail)
        ? parsed.detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join(" ")
        : parsed.detail;
    } catch {
      message = detail;
    }
    throw new Error(message || `Request failed with ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function getExamples(): Promise<ExamplePrompt[]> {
  return request<ExamplePrompt[]>("/api/examples");
}

export function generateFlow(prompt: string): Promise<GenerateResponse> {
  return request<GenerateResponse>("/api/flows/generate", {
    method: "POST",
    body: JSON.stringify({ prompt })
  });
}

export function validateFlow(flow: Flow) {
  return request("/api/flows/validate", {
    method: "POST",
    body: JSON.stringify(flow)
  });
}

export function simulateFlow(
  flowId: string,
  userMessages: string[],
  mockApiResults?: Record<string, unknown>
): Promise<SimulationResult> {
  return request<SimulationResult>(`/api/flows/${flowId}/simulate`, {
    method: "POST",
    body: JSON.stringify({ user_messages: userMessages, mock_api_results: mockApiResults ?? {} })
  });
}
