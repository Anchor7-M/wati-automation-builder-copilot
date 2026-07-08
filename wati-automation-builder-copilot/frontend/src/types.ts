export type NodeType =
  | "trigger"
  | "send_message"
  | "ask_question"
  | "condition"
  | "api_call"
  | "assign_team"
  | "wait"
  | "end";

export type FlowNode = {
  id: string;
  type: NodeType;
  label: string;
  config: Record<string, unknown>;
  position?: { x: number; y: number } | null;
};

export type FlowEdge = {
  id: string;
  source: string;
  target: string;
  label?: string | null;
  condition?: Record<string, unknown> | null;
};

export type Flow = {
  id: string;
  name: string;
  version: number;
  source_prompt: string;
  trigger_type: string;
  nodes: FlowNode[];
  edges: FlowEdge[];
  variables: Record<string, unknown>;
  created_at: string;
};

export type ValidationIssue = {
  severity: "info" | "warning" | "error";
  code: string;
  node_id?: string | null;
  message: string;
  suggestion: string;
};

export type TestCase = {
  name: string;
  user_messages: string[];
  mock_api_results?: Record<string, unknown>;
  expected: string;
};

export type GenerateResponse = {
  flow: Flow;
  explanation: string;
  review: ValidationIssue[];
  suggested_test_cases: TestCase[];
};

export type SimulationStep = {
  step_number: number;
  node_id: string;
  node_type: string;
  input?: string | null;
  output?: string | null;
  action?: Record<string, unknown> | null;
  next_node_id?: string | null;
  notes?: string | null;
};

export type SimulationResult = {
  status: "completed" | "waiting_for_user" | "stopped_with_error" | "max_steps_exceeded";
  trace: SimulationStep[];
  variables: Record<string, unknown>;
  actions: Record<string, unknown>[];
  bot_messages: string[];
  warnings: string[];
};

export type ExamplePrompt = {
  name: string;
  prompt: string;
};
