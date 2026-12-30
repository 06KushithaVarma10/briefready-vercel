
import React, { useState } from "react";
import "./App.css";

const API_URL = "https://briefready-backend-nine.vercel.app";

const sampleRequest =
  "I want a restaurant website where customers can view the menu, book tables and order food online. My budget is Rs. 20,000 and I need it within one month.";

const categories = [
  "confirmed",
  "unclear",
  "missing",
  "contradictions",
];

const label = {
  confirmed: "✓ Confirmed",
  unclear: "? Unclear",
  missing: "! Missing",
  contradictions: "⚠ Contradictions",
};

function textOf(value) {
  if (!value) return "";
  if (typeof value === "string") return value;

  if (typeof value === "object") {
    return (
      value.text ||
      value.message ||
      value.title ||
      value.value ||
      Object.values(value).join(", ")
    );
  }

  return String(value);
}

function normalizeItems(items) {
  if (!Array.isArray(items)) return [];

  return items.map((item) => {
    if (typeof item === "string") {
      return {
        title: item,
        evidence: "",
        question: "",
      };
    }

    return {
      ...item,
      title: textOf(item.title || item.name),
      evidence: item.evidence || "",
      question: item.question || "",
    };
  });
}

function normalizeResult(data) {
  const projectTypes = Array.isArray(data.project_types)
    ? data.project_types
    : data.project_type
    ? [data.project_type]
    : ["General Project"];

  return {
    confirmed: normalizeItems(data.confirmed),
    unclear: normalizeItems(data.unclear),
    missing: normalizeItems(data.missing),
    optional: normalizeItems(data.optional),
    contradictions: normalizeItems(data.contradictions),
    projectTypes,
    summary: data.summary || "",
    coverage: data.coverage || 0,
    coverageNote: data.coverage_note || "",
    totalQuestions: data.total_questions || 0,
    mode: data.analysis_type || "LOCAL RULE-BASED ANALYSIS",
  };
}

function buildBrief(result, request) {
  const section = (title, items) => {
    return (
      title +
      "\n" +
      (items.length
        ? items
            .map((item, index) => {
              let output = `${index + 1}. ${item.title}`;

              if (item.evidence) {
                output += `\nEvidence: ${textOf(item.evidence)}`;
              }

              if (item.question) {
                output += `\nClarification: ${item.question}`;
              }

              return output;
            })
            .join("\n\n")
        : "None identified.")
    );
  };

  return `BRIEFREADY — PROJECT SCOPE BRIEF

PROJECT TYPE
${result.projectTypes.join(", ")}

ORIGINAL CLIENT REQUEST
${request}

PROJECT SUMMARY
${result.summary || "Based on the information provided by the client."}

${section("CONFIRMED REQUIREMENTS", result.confirmed)}

${section("UNCLEAR REQUIREMENTS", result.unclear)}

${section("MISSING DECISIONS", result.missing)}

${section("CONTRADICTIONS", result.contradictions)}

${section("OPTIONAL FEATURES AND SUGGESTIONS", result.optional)}

IMPORTANT NOTE
Optional features and unresolved requirements must be discussed and approved before becoming project commitments.

Generated using BriefReady — ScopeGuard.`;
}

function App() {
  const [request, setRequest] = useState("");
  const [result, setResult] = useState(null);
  const [brief, setBrief] = useState("");
  const [checked, setChecked] = useState([]);

  const [loading, setLoading] = useState(false);
  const [improving, setImproving] = useState(false);
  const [improved, setImproved] = useState("");

  const [chatOpen, setChatOpen] = useState(false);
  const [chatLoading, setChatLoading] = useState(false);
  const [message, setMessage] = useState("");

  const [chat, setChat] = useState([
    {
      role: "assistant",
      content:
        "Hello! I am ScopeGuard. I can help you identify missing requirements, understand unclear scope and prepare questions for your client.",
    },
  ]);

  const [selectedAnswers, setSelectedAnswers] = useState([]);
  const [status, setStatus] = useState("");

  const coverage = result ? result.coverage : 0;

  function notify(text) {
    setStatus(text);

    window.setTimeout(() => {
      setStatus("");
    }, 3000);
  }

  function reset(value) {
    setRequest(value);
    setResult(null);
    setBrief("");
    setChecked([]);
    setImproved("");
    setSelectedAnswers([]);
  }

  function acceptImprovedRequest() {
    if (!improved.trim()) {
      notify("No improved request available.");
      return;
    }

    reset(improved.trim());
    notify("AI-improved request accepted and added to the input box.");
  }

  async function analyze() {
    if (!request.trim()) {
      notify("Please enter a client request.");
      return;
    }

    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/analyze`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          request: request,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Analysis failed.");
      }

      const normalized = normalizeResult(data);

      setResult(normalized);
      setBrief(buildBrief(normalized, request));
      setChecked([]);

      notify("Project scope analyzed successfully.");
    } catch (error) {
      console.error(error);
      notify(
        "Unable to connect to the backend. Check whether Flask is running."
      );
    } finally {
      setLoading(false);
    }
  }

  async function improve() {
    if (!request.trim()) {
      notify("Enter a client request first.");
      return;
    }

    setImproving(true);

    try {
      const response = await fetch(`${API_URL}/improve`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          request: request,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "AI improvement failed.");
      }

      setImproved(
        data.improved_request ||
          data.improved ||
          data.reply ||
          ""
      );

      notify("AI-improved request generated.");
    } catch (error) {
      console.error(error);
      notify(error.message);
    } finally {
      setImproving(false);
    }
  }

  async function send(event) {
    event.preventDefault();

    if (!message.trim() || chatLoading) return;

    const userMessage = {
      role: "user",
      content: message.trim(),
    };

    const updatedChat = [...chat, userMessage];

    setChat(updatedChat);
    setMessage("");
    setChatLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          request: request,
          message: userMessage.content,
          messages: updatedChat.slice(1),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Chatbot request failed.");
      }

      setChat((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            data.reply ||
            data.response ||
            "I could not generate a response.",
        },
      ]);
    } catch (error) {
      console.error(error);

      setChat((previous) => [
        ...previous,
        {
          role: "assistant",
          content: `Unable to connect to the AI service. ${error.message}`,
        },
      ]);
    } finally {
      setChatLoading(false);
    }
  }

  function toggleAnswer(index) {
    setSelectedAnswers((previous) =>
      previous.includes(index)
        ? previous.filter((item) => item !== index)
        : [...previous, index]
    );
  }

  function applyAnswers() {
    if (!selectedAnswers.length) {
      notify("Select the client answers first.");
      return;
    }

    const answers = chat
      .filter(
        (item, index) =>
          item.role === "user" &&
          selectedAnswers.includes(index)
      )
      .map((item) => `- ${item.content}`)
      .join("\n");

    const updatedRequest =
      request + "\n\nCONFIRMED CLIENT CLARIFICATIONS:\n" + answers;

    reset(updatedRequest);
    setChatOpen(false);

    notify("Answers added. Analyze the updated request.");
  }

  async function copy(text, name) {
    try {
      await navigator.clipboard.writeText(text);
      notify(`${name} copied.`);
    } catch {
      notify("Unable to copy.");
    }
  }

  const questions = result
    ? [
        ...result.contradictions,
        ...result.unclear,
        ...result.missing,
      ].filter((item) => item.question)
    : [];

  return (
    <div className="app-shell">
      <header className="navbar">
        <div className="logo">
          <div className="logo-icon">B</div>
          <div>
            <strong>BriefReady</strong>
            <span>ScopeGuard</span>
          </div>
        </div>

        <div className="nav-badge">
          PROJECT SCOPE INTELLIGENCE
        </div>
      </header>

      <main className="main-container">
        <section className="hero">
          <div className="eyebrow">
            ✦ YOUR PROJECT CLARITY WORKSPACE
          </div>

          <h1>
            Don't just understand the project.
            <br />
            <span>Know what you're agreeing to.</span>
          </h1>

          <p>
            Transform informal client requests into structured,
            evidence-backed project briefs.
          </p>
        </section>

        <section className="input-card">
          <div className="section-heading">
            <div>
              <span className="step-label">
                01 — PROJECT INPUT
              </span>
              <h2>Analyze a client request</h2>
              <p>
                Paste the original message from your client below.
              </p>
            </div>

            <button
              className="secondary-button"
              onClick={() => reset(sampleRequest)}
            >
              ✨ Try sample request
            </button>
          </div>

          <textarea
            className="request-input"
            placeholder="Example: I need a website for my bakery with online ordering..."
            value={request}
            onChange={(event) => reset(event.target.value)}
          />

          <div className="input-footer">
            <span>{request.length} characters</span>

            <div className="input-actions">
              <button
                className="secondary-button"
                disabled={improving || loading}
                onClick={improve}
              >
                {improving
                  ? "Improving..."
                  : "✨ Improve Request with AI"}
              </button>

              <button
                className="primary-button"
                disabled={loading || improving}
                onClick={analyze}
              >
                {loading
                  ? "Analyzing..."
                  : "Analyze Project →"}
              </button>
            </div>
          </div>

          {improved && (
            <div className="ai-result">
              <h3>✨ AI-improved request</h3>

              <p>
                Review the suggestions before sharing them with
                your client. Suggestions are not confirmed
                requirements.
              </p>

              <textarea
                className="request-input"
                value={improved}
                onChange={(event) =>
                  setImproved(event.target.value)
                }
              />

              <div className="input-actions">
                <button
                  className="primary-button"
                  onClick={acceptImprovedRequest}
                >
                  ✓ Accept
                </button>

                <button
                  className="secondary-button"
                  onClick={() => setImproved("")}
                >
                  Dismiss
                </button>
              </div>
            </div>
          )}
        </section>

        {!result && (
          <section className="empty-state">
            <div className="empty-icon">✦</div>
            <h3>
              Your scope analysis will appear here
            </h3>
            <p>
              Identify confirmed requirements, unclear wording,
              missing decisions and conflicting instructions.
            </p>
          </section>
        )}

        {result && (
          <>
            <section className="dashboard-heading">
              <div>
                <span className="step-label">
                  02 — SCOPE ANALYSIS
                </span>

                <h2>Project scope dashboard</h2>

                <p>
                  Project type:{" "}
                  {result.projectTypes.join(", ")}
                </p>
              </div>

              <span className="status-badge">
                {result.mode}
              </span>
            </section>

            <section className="stats-grid">
              <div className="stat-card readiness-card">
                <p>Confirmed scope coverage</p>
                <h3>{coverage}%</h3>

                <div className="progress-track">
                  <div
                    className="progress-fill"
                    style={{ width: `${coverage}%` }}
                  />
                </div>

                <small>
                  {result.coverageNote ||
                    "Percentage of identified scope items classified as confirmed. Not a guarantee of project readiness."}
                </small>
              </div>

              {categories.map((category) => (
                <div
                  key={category}
                  className={`stat-card ${
                    category === "contradictions"
                      ? "stat-conflict"
                      : "stat-" + category
                  }`}
                >
                  <p>{label[category]}</p>

                  <h3
                    className={
                      category === "confirmed"
                        ? "green"
                        : category === "unclear"
                        ? "orange"
                        : category === "missing"
                        ? "red"
                        : "purple"
                    }
                  >
                    {result[category].length}
                  </h3>
                </div>
              ))}
            </section>

            <section className="requirements-grid">
              {categories.map((category) => (
                <div
                  className={`requirement-column ${
                    category === "contradictions"
                      ? "conflict"
                      : category
                  }-column`}
                  key={category}
                >
                  <div className="column-title">
                    <h3>{label[category]}</h3>
                    <span>{result[category].length}</span>
                  </div>

                  {!result[category].length && (
                    <p className="empty-column">
                      No items identified.
                    </p>
                  )}

                  {result[category].map((item, index) => (
                    <div
                      className="requirement-card"
                      key={index}
                    >
                      <strong>{item.title}</strong>

                      {item.evidence && (
                        <>
                          <p>Source evidence:</p>

                          <blockquote>
                            “{textOf(item.evidence)}”
                          </blockquote>
                        </>
                      )}

                      {item.question && (
                        <p className="question-text">
                          {item.question}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              ))}
            </section>

            <section className="requirement-column optional-column">
              <div className="column-title">
                <h3>
                  ✦ Optional Features & Suggestions
                </h3>
                <span>{result.optional.length}</span>
              </div>

              <p className="empty-column">
                Suggestions for consideration, not
                compulsory requirements.
              </p>

              {!result.optional.length && (
                <p>No optional features identified.</p>
              )}

              {result.optional.map((item, index) => (
                <div
                  className="requirement-card"
                  key={index}
                >
                  <strong>{item.title}</strong>

                  {item.question && (
                    <p className="question-text">
                      {item.question}
                    </p>
                  )}
                </div>
              ))}
            </section>

            <section className="output-grid">
              <div className="output-card">
                <span className="step-label">
                  03 — EDITABLE OUTPUT
                </span>

                <h2>Project brief</h2>
                <p>Edit it before sharing.</p>

                <textarea
                  className="brief-editor"
                  value={brief}
                  onChange={(event) =>
                    setBrief(event.target.value)
                  }
                />

                <div className="brief-print-content">
                  {brief}
                </div>

                <div className="brief-actions">
                  <button
                    className="primary-button"
                    onClick={() => window.print()}
                  >
                    ↓ Download Project Brief PDF
                  </button>

                  <button
                    className="secondary-button"
                    onClick={() =>
                      copy(brief, "Project brief")
                    }
                  >
                    Copy Project Brief
                  </button>
                </div>
              </div>

              <div className="output-card">
                <span className="step-label">
                  04 — ACTION CENTER
                </span>

                <h2>Deliverables checklist</h2>

                <p>
                  {checked.length} of{" "}
                  {result.confirmed.length} completed
                </p>

                <div className="checklist">
                  {result.confirmed.map((item, index) => (
                    <label
                      className="check-item"
                      key={index}
                    >
                      <input
                        type="checkbox"
                        checked={checked.includes(index)}
                        onChange={() =>
                          setChecked((previous) =>
                            previous.includes(index)
                              ? previous.filter(
                                  (item) => item !== index
                                )
                              : [...previous, index]
                          )
                        }
                      />

                      {item.title}
                    </label>
                  ))}
                </div>

                <div className="column-title">
                  <h3>Client clarification questions</h3>
                  <span>{questions.length}</span>
                </div>

                {!questions.length && (
                  <p className="empty-column">
                    No clarification questions identified.
                  </p>
                )}

                {questions.map((item, index) => (
                  <div
                    className="requirement-card"
                    key={index}
                  >
                    <strong>{item.title}</strong>

                    <p className="question-text">
                      {item.question}
                    </p>

                    <small>
                      {item.priority || "Clarification"}
                    </small>
                  </div>
                ))}

                <button
                  className="secondary-button"
                  onClick={() =>
                    copy(
                      questions
                        .map(
                          (item, index) =>
                            `${index + 1}. ${item.question}`
                        )
                        .join("\n"),
                      "Clarification questions"
                    )
                  }
                >
                  Copy Questions
                </button>
              </div>
            </section>
          </>
        )}

        <footer className="footer">
          <p>BriefReady — ScopeGuard</p>

          <span>
            Don't let assumptions become project commitments.
          </span>
        </footer>
      </main>

      {chatOpen && (
        <aside
          className="scope-chat"
          aria-label="ScopeGuard chatbot"
        >
          <div className="scope-chat-header">
            <strong>✦ Ask ScopeGuard</strong>

            <button
              onClick={() => setChatOpen(false)}
              aria-label="Close chat"
            >
              ×
            </button>
          </div>

          <div
            className="scope-chat-body"
            aria-live="polite"
          >
            {chat.map((item, index) => (
              <div
                className={`scope-message ${item.role}`}
                key={index}
              >
                <div>{item.content}</div>

                {item.role === "user" && (
                  <label>
                    <input
                      type="checkbox"
                      checked={selectedAnswers.includes(index)}
                      onChange={() => toggleAnswer(index)}
                    />

                    Confirmed client answer
                  </label>
                )}
              </div>
            ))}

            {chatLoading && <div>Thinking…</div>}
          </div>

          <button
            className="secondary-button"
            onClick={applyAnswers}
          >
            Add my answers to request
          </button>

          <form onSubmit={send}>
            <textarea
              placeholder="Ask a scope question…"
              value={message}
              onChange={(event) =>
                setMessage(event.target.value)
              }
            />

            <button
              className="primary-button"
              disabled={chatLoading}
            >
              Send
            </button>
          </form>
        </aside>
      )}

      {!chatOpen && (
        <button
          className="primary-button scope-chat-toggle"
          onClick={() => setChatOpen(true)}
        >
          ✦ Ask ScopeGuard
        </button>
      )}

      {status && <div className="toast">{status}</div>}
    </div>
  );
}

export default App;