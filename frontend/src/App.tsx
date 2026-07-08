import { useEffect, useMemo, useState } from "react";
import { Wand2 } from "lucide-react";
import FlowGraph from "./FlowGraph";
import ReviewPanel from "./ReviewPanel";
import SimulationPanel from "./SimulationPanel";
import { generateFlow, getExamples, simulateFlow } from "./api";
import type { ExamplePrompt, GenerateResponse, SimulationResult } from "./types";

const fallbackPrompt =
  "When a new contact messages us, ask if they are a buyer or seller, then route buyers to sales and send sellers our help article.";

export default function App() {
  const [examples, setExamples] = useState<ExamplePrompt[]>([]);
  const [prompt, setPrompt] = useState(fallbackPrompt);
  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [activeTab, setActiveTab] = useState("Explanation");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedTest, setSelectedTest] = useState("");
  const [userMessages, setUserMessages] = useState("buyer");
  const [simulation, setSimulation] = useState<SimulationResult | undefined>();
  const [runningSimulation, setRunningSimulation] = useState(false);

  useEffect(() => {
    getExamples().then(setExamples).catch(() => setExamples([]));
  }, []);

  const selectedTestCase = useMemo(
    () => result?.suggested_test_cases.find((test) => test.name === selectedTest),
    [result?.suggested_test_cases, selectedTest]
  );

  async function handleGenerate() {
    setLoading(true);
    setError("");
    setSimulation(undefined);
    try {
      const next = await generateFlow(prompt);
      setResult(next);
      setActiveTab("Explanation");
      const firstTest = next.suggested_test_cases[0];
      setSelectedTest(firstTest?.name ?? "");
      setUserMessages(firstTest?.user_messages.join("\n") ?? "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate flow.");
    } finally {
      setLoading(false);
    }
  }

  function handleTestChange(name: string) {
    setSelectedTest(name);
    const test = result?.suggested_test_cases.find((item) => item.name === name);
    setUserMessages(test?.user_messages.join("\n") ?? userMessages);
  }

  async function handleRunSimulation() {
    if (!result?.flow) {
      return;
    }
    setRunningSimulation(true);
    setError("");
    try {
      const messages = userMessages
        .split(/\n|,/)
        .map((message) => message.trim())
        .filter(Boolean);
      const next = await simulateFlow(result.flow.id, messages, selectedTestCase?.mock_api_results);
      setSimulation(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not run simulation.");
    } finally {
      setRunningSimulation(false);
    }
  }

  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <h1>Wati Automation Builder Copilot</h1>
          <p>Generate, review, and simulate Wati-style chatbot automations from plain English.</p>
        </div>
      </header>

      <section className="workspace">
        <aside className="prompt-panel">
          <label>
            Automation prompt
            <textarea value={prompt} onChange={(event) => setPrompt(event.target.value)} />
          </label>

          <div className="example-list">
            {examples.map((example) => (
              <button key={example.name} onClick={() => setPrompt(example.prompt)}>
                {example.name}
              </button>
            ))}
          </div>

          <button className="primary icon-button" onClick={handleGenerate} disabled={loading || prompt.trim().length === 0}>
            <Wand2 size={18} />
            {loading ? "Generating" : "Generate Flow"}
          </button>
          {error && <p className="error-message">{error}</p>}
        </aside>

        <section className="graph-panel">
          <div className="panel-heading">
            <div>
              <strong>{result?.flow.name ?? "Generated flow"}</strong>
              <span>{result?.flow.trigger_type ?? "Waiting for prompt"}</span>
            </div>
          </div>
          <FlowGraph flow={result?.flow} />
        </section>

        <ReviewPanel
          explanation={result?.explanation}
          review={result?.review ?? []}
          testCases={result?.suggested_test_cases ?? []}
          activeTab={activeTab}
          onTabChange={setActiveTab}
          json={result?.flow}
        />
      </section>

      <SimulationPanel
        testCases={result?.suggested_test_cases ?? []}
        selectedTest={selectedTest}
        userMessages={userMessages}
        simulation={simulation}
        running={runningSimulation}
        onSelectedTestChange={handleTestChange}
        onUserMessagesChange={setUserMessages}
        onRun={handleRunSimulation}
      />
    </main>
  );
}
