import type { TestCase, ValidationIssue } from "./types";

type Props = {
  explanation?: string;
  review: ValidationIssue[];
  testCases: TestCase[];
  activeTab: string;
  onTabChange: (tab: string) => void;
  json?: unknown;
};

const tabs = ["Explanation", "Review", "Tests", "JSON"];

export default function ReviewPanel({ explanation, review, testCases, activeTab, onTabChange, json }: Props) {
  return (
    <section className="side-panel">
      <div className="tabs">
        {tabs.map((tab) => (
          <button className={activeTab === tab ? "active" : ""} key={tab} onClick={() => onTabChange(tab)}>
            {tab}
          </button>
        ))}
      </div>

      {activeTab === "Explanation" && <p className="explanation">{explanation ?? "Generate a flow to read the explanation."}</p>}

      {activeTab === "Review" && (
        <div className="issue-list">
          {review.length === 0 ? (
            <p className="muted">No blocking issues found.</p>
          ) : (
            review.map((issue) => (
              <article className={`issue issue-${issue.severity}`} key={`${issue.code}-${issue.node_id ?? "flow"}`}>
                <div>
                  <strong>{issue.code}</strong>
                  <span>{issue.severity}</span>
                </div>
                <p>{issue.message}</p>
                <small>{issue.suggestion}</small>
              </article>
            ))
          )}
        </div>
      )}

      {activeTab === "Tests" && (
        <div className="test-list">
          {testCases.length === 0 ? (
            <p className="muted">Suggested test cases will appear here.</p>
          ) : (
            testCases.map((test) => (
              <article key={test.name} className="test-case">
                <strong>{test.name}</strong>
                <span>{test.user_messages.join(", ") || "No user input"}</span>
                <small>{test.expected}</small>
              </article>
            ))
          )}
        </div>
      )}

      {activeTab === "JSON" && <pre className="json-block">{json ? JSON.stringify(json, null, 2) : "{}"}</pre>}
    </section>
  );
}
