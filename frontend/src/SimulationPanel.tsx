import { Play } from "lucide-react";
import type { SimulationResult, TestCase } from "./types";

type Props = {
  testCases: TestCase[];
  selectedTest: string;
  userMessages: string;
  simulation?: SimulationResult;
  running: boolean;
  onSelectedTestChange: (value: string) => void;
  onUserMessagesChange: (value: string) => void;
  onRun: () => void;
};

export default function SimulationPanel({
  testCases,
  selectedTest,
  userMessages,
  simulation,
  running,
  onSelectedTestChange,
  onUserMessagesChange,
  onRun
}: Props) {
  return (
    <section className="simulation">
      <div className="simulation-controls">
        <label>
          Suggested test
          <select value={selectedTest} onChange={(event) => onSelectedTestChange(event.target.value)}>
            <option value="">Custom input</option>
            {testCases.map((test) => (
              <option value={test.name} key={test.name}>
                {test.name}
              </option>
            ))}
          </select>
        </label>
        <label className="message-input">
          User messages
          <textarea value={userMessages} onChange={(event) => onUserMessagesChange(event.target.value)} placeholder="buyer&#10;or one message per line" />
        </label>
        <button className="primary icon-button" onClick={onRun} disabled={running}>
          <Play size={18} />
          {running ? "Running" : "Run Simulation"}
        </button>
      </div>

      <div className="simulation-output">
        {!simulation ? (
          <p className="empty-state">Run a simulation to see the trace, bot messages, variables, and actions.</p>
        ) : (
          <>
            <div className={`status-pill status-${simulation.status}`}>{simulation.status}</div>
            <div className="timeline">
              {simulation.trace.map((step) => (
                <article key={`${step.step_number}-${step.node_id}`}>
                  <span>{step.step_number}</span>
                  <div>
                    <strong>{step.node_type}</strong>
                    <p>{step.output ?? step.notes ?? step.node_id}</p>
                    {step.input && <small>User: {step.input}</small>}
                  </div>
                </article>
              ))}
            </div>
            <div className="simulation-columns">
              <ResultBlock title="Bot messages" value={simulation.bot_messages} />
              <ResultBlock title="Variables" value={simulation.variables} />
              <ResultBlock title="Actions" value={simulation.actions} />
              {simulation.warnings.length > 0 && <ResultBlock title="Warnings" value={simulation.warnings} />}
            </div>
          </>
        )}
      </div>
    </section>
  );
}

function ResultBlock({ title, value }: { title: string; value: unknown }) {
  return (
    <div className="result-block">
      <strong>{title}</strong>
      <pre>{JSON.stringify(value, null, 2)}</pre>
    </div>
  );
}
