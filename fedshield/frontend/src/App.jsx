import React, { Component, useEffect, useState } from "react";
import { api } from "./api";
import LiveMonitor from "./components/LiveMonitor";
import ComparisonChart from "./components/ComparisonChart";
import RoundsChart from "./components/RoundsChart";
import { Panel } from "./components/ui";

class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error("ErrorBoundary caught an error:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: 16, background: "rgba(248, 113, 113, 0.12)", border: "1px solid var(--danger)", borderRadius: 8, color: "var(--danger)", fontFamily: "var(--mono)", fontSize: 12 }}>
          ⚠️ Render Error: {this.state.error?.toString()}
        </div>
      );
    }
    return this.props.children;
  }
}

export default function App() {
  const [arch, setArch]         = useState(null);
  const [summary, setSummary]   = useState(null);
  const [rounds, setRounds]     = useState([]);
  const [apiUp, setApiUp]       = useState(true);

  useEffect(() => {
    api.health().then(() => setApiUp(true)).catch(() => setApiUp(false));
    api.architecture().then(setArch).catch(() => {});
    api.summary().then(setSummary).catch(() => {});
    api.rounds().then(res => setRounds(res?.round_history || [])).catch(() => {});
  }, []);

  const localAcc = summary?.comparison?.local_only_avg_accuracy ?? 0.778;
  const centAcc  = summary?.comparison?.centralized_accuracy ?? 0.921;
  const fedAcc   = summary?.comparison?.federated_accuracy ?? 0.884;

  return (
    <div style={{ maxWidth: 1320, margin: "0 auto", padding: "32px 24px 80px", position: "relative", zIndex: 1 }}>
      {/* Top Header */}
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 32, flexWrap: "wrap", gap: 16 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <ShieldMark />
          <div>
            <h1 style={{
              fontSize: 24,
              fontFamily: "var(--title)",
              letterSpacing: "-0.02em",
              background: "linear-gradient(135deg, #1A1A1A 30%, var(--cyan) 100%)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }}>
              FEDSHIELD
            </h1>
            <p style={{ fontSize: 12.5, color: "var(--text-dim)", marginTop: 2, fontWeight: 400 }}>
              Federated network intrusion detection prototype — collaborative threat detection without shared raw traffic
            </p>
          </div>
        </div>
        <div className="badge" style={{
          color: apiUp ? "var(--safe)" : "var(--danger)",
          background: apiUp ? "var(--safe-dim)" : "var(--danger-dim)",
          borderColor: apiUp ? "var(--safe)" : "var(--danger)",
          padding: "6px 14px",
          boxShadow: apiUp ? "0 0 12px rgba(52, 211, 153, 0.2)" : "none"
        }}>
          <span className="dot" style={{ background: apiUp ? "var(--safe)" : "var(--danger)", animation: apiUp ? "pulse-node 2s infinite" : "none" }} />
          {apiUp ? "API CONNECTED" : "API OFFLINE"}
        </div>
      </header>

      {!apiUp && (
        <Panel style={{ marginBottom: 24, borderColor: "var(--danger)" }}>
          <p style={{ fontSize: 13, color: "var(--text-dim)" }}>
            Can't reach the FedShield backend at <span className="mono">http://127.0.0.1:8000</span>.
            Start it with <span className="mono" style={{ color: "var(--cyan)" }}>uvicorn api:app --reload --port 8000</span> from the <span className="mono">backend/</span> folder — see README.md.
          </p>
        </Panel>
      )}

      {/* Live Monitor Section */}
      <section style={{ marginBottom: 28 }}>
        <ErrorBoundary>
          <LiveMonitor />
        </ErrorBoundary>
      </section>

      {/* Performance Graphs Grid */}
      <section style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginBottom: 28 }}>
        {/* FL Round Convergence Graph */}
        <Panel eyebrow="Federated Learning" title="Global Accuracy per FedAvg Round">
          <div style={{ marginTop: 10 }}>
            <ErrorBoundary>
              <RoundsChart history={rounds} />
            </ErrorBoundary>
          </div>
        </Panel>

        {/* Model Accuracy Comparison Bar Chart */}
        <Panel eyebrow="Baseline Evaluation" title="Architecture Accuracy Comparison">
          <div style={{ marginTop: 10 }}>
            <ErrorBoundary>
              <ComparisonChart
                localOnly={localAcc}
                centralized={centAcc}
                federated={fedAcc}
              />
            </ErrorBoundary>
          </div>
        </Panel>
      </section>

      {/* Privacy Guarantee */}
      <section style={{ marginBottom: 28 }}>
        <Panel eyebrow="Data flow" title="Privacy guarantee">
          <p style={{ fontSize: 13, lineHeight: 1.65, color: "var(--text-dim)" }}>
            {arch?.privacy_note || "Each organization trains locally on private network-traffic data. Only model weight updates are sent to the federated server -- raw traffic never leaves the client."}
          </p>
          <div style={{ marginTop: 16 }}>
            <div className="mono" style={{ fontSize: 10, fontWeight: 600, color: "var(--text-faint)", textTransform: "uppercase", marginBottom: 10, letterSpacing: "0.08em" }}>
              Detectable Attack Vectors
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
              {arch?.attack_types?.map((a) => (
                <span key={a} className="badge" style={{ color: "var(--cyan)", background: "var(--cyan-dim)", borderColor: "var(--hairline-bright)" }}>
                  {a}
                </span>
              )) || ["DoS", "PortScan", "BruteForce", "Botnet", "WebAttack"].map((a) => (
                <span key={a} className="badge" style={{ color: "var(--cyan)", background: "var(--cyan-dim)", borderColor: "var(--hairline-bright)" }}>
                  {a}
                </span>
              ))}
            </div>
          </div>
        </Panel>
      </section>

      <footer style={{ marginTop: 48, textAlign: "center", fontSize: 11, color: "var(--text-faint)" }} className="mono">
        FedShield — SIH prototype · PyTorch + Flower (FedAvg) + FastAPI + React
      </footer>
    </div>
  );
}

function ShieldMark() {
  return (
    <svg width="38" height="38" viewBox="0 0 34 34" style={{ filter: "drop-shadow(0 0 10px rgba(56, 189, 248, 0.4))" }}>
      <path d="M17 2 L30 7 V16 C30 24 24.5 29.5 17 32 C9.5 29.5 4 24 4 16 V7 Z"
        fill="rgba(15, 23, 42, 0.9)" stroke="var(--cyan)" strokeWidth="1.6" />
      <path d="M11 17 L15 21 L23 12" fill="none" stroke="var(--cyan)" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
