
import { useState } from "react";
import "./App.css";

function App() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleAsk() {
    if (!question.trim()) {
      setError("Please enter a question.");
      return;
    }

    setLoading(true);
    setResult(null);
    setError("");

    try {
      const response = await fetch("http://127.0.0.1:8000/ask", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ question }),
      });

      if (!response.ok) {
        throw new Error("The backend returned an error.");
      }

      const data = await response.json();
      setResult(data);
    } catch (err) {
      console.error("Request failed:", err);
      setError(
        err.message || "Something went wrong while processing your question."
      );
    } finally {
      setLoading(false);x
    }
  }

  return (
    <main className="app">
      <section className="chat-card">
        <h1>Self-Healing RAG</h1>
        <p className="subtitle">
          Ask questions and get answers grounded in your documents.
        </p>

        <label htmlFor="question">Your question</label>

        <textarea
          id="question"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Example: What is Supervised Learning?"
          rows={4}
        />

        <button onClick={handleAsk} disabled={loading}>
          {loading ? "Thinking..." : "Ask Question"}
        </button>

        {error && <p className="error">{error}</p>}

        {result && (
          <section className="answer">
            <h2>Answer</h2>

            {result.answer ? (
              <p>{result.answer}</p>
            ) : (
              <p>{result.message}</p>
            )}

            <p className={result.verified ? "verified" : "unverified"}>
              {result.verified
                ? "✓ Verification passed"
                : "⚠ No verified answer"}
            </p>
          </section>
        )}
      </section>
    </main>
  );
}

export default App;
