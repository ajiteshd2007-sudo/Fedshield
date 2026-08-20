import React, { useState } from "react";
import { api } from "../api";
import { PRESETS } from "../presets";
import { SeverityBadge } from "./ui";

function SolutionBox({ solution }) {
  const [expanded, setExpanded] = useState(true);
  if (!solution) return null;
  const lines = solution.split("\n");
  const title = lines[0];
  const body  = lines.slice(1);
  return (
    <div style={{
      marginTop: 14,
      marginBottom: 18,
      border: "1px solid var(--warn)",
      borderRadius: 6,
      overflow: "hidden",
      fontSize: 10.5,
      fontFamily: "var(--mono)",
    }}>
      <button
        onClick={() => setExpanded(e => !e)}
        style={{
          width: "100%",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          padding: "8px 12px",
          background: "rgba(251,191,36,0.12)",
          border: "none",
          cursor: "pointer",
          color: "var(--warn)",
          fontFamily: "var(--mono)",
          fontWeight: "bold",
          fontSize: 11,
          textAlign: "left",
        }}
      >
        <span>🛠 {title}</span>
        <span style={{ fontSize: 11 }}>{expanded ? "▲" : "▼"}</span>
      </button>
      {expanded && (
        <div style={{
          padding: "10px 12px",
          background: "rgba(251,191,36,0.05)",
          color: "var(--text-dim)",
          lineHeight: 1.6,
        }}>
          {body.map((line, i) => (
            <div key={i} style={{ marginBottom: 4 }}>{line}</div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function PredictionPanel() {
  const [preset, setPreset] = useState("Normal browsing");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  async function run() {
    setLoading(true);
    setError(null);
    try {
      const res = await api.predict(PRESETS[preset]);
      setResult(res);
    } catch (e) {
      setError("Could not reach the FedShield API — is uvicorn running on :8000?");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 14 }}>
        {Object.keys(PRESETS).map((name) => (
          <button
            key={name}
            onClick={() => setPreset(name)}
            style={{
              fontFamily: "var(--mono)", fontSize: 11.5, padding: "7px 12px", borderRadius: 7,
              border: `1px solid ${preset === name ? "var(--cyan)" : "var(--hairline)"}`,
              background: preset === name ? "var(--cyan-glow)" : "transparent",
              color: preset === name ? "var(--cyan)" : "var(--text-dim)",
            }}
          >
            {name}
          </button>
        ))}
      </div>

      <button
        onClick={run}
        disabled={loading}
        style={{
          fontFamily: "var(--mono)", fontSize: 12.5, fontWeight: 600, letterSpacing: "0.02em",
          padding: "10px 18px", borderRadius: 7, border: "1px solid var(--cyan)",
          background: "var(--cyan)", color: "#03181c", opacity: loading ? 0.6 : 1,
        }}
      >
        {loading ? "analyzing…" : "Analyze traffic sample →"}
      </button>

      {error && <p style={{ color: "var(--danger)", fontSize: 12.5, marginTop: 12 }}>{error}</p>}

      {result && !error && (
        <div style={{ marginTop: 18, animation: "fade-up 0.3s ease" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
            <span className="mono" style={{ fontSize: 20, fontWeight: 700, color: result.prediction === "NORMAL" ? "var(--safe)" : "var(--danger)" }}>
              {result.prediction}
            </span>
            <SeverityBadge severity={result.severity} />
            <span style={{ fontSize: 12, color: "var(--text-dim)" }}>confidence {(result.confidence * 100).toFixed(1)}%</span>
          </div>

          {result.prediction === "ATTACK" && result.attack_type && (
            <div style={{
              padding: "8px 12px", background: "rgba(239,68,68,0.12)",
              border: "1px solid var(--danger)", borderRadius: 6,
              color: "var(--danger)", fontWeight: "bold", fontSize: 12,
              textAlign: "center", textTransform: "uppercase", letterSpacing: "0.05em",
              boxShadow: "0 0 10px rgba(248,113,113,0.15)", marginBottom: 12
            }}>
              ⚠️ THREAT DETECTED: {result.attack_type}
            </div>
          )}

          {result.prediction === "ATTACK" && result.solution && (
            <SolutionBox solution={result.solution} />
          )}

          {Object.entries(result.probabilities).map(([cls, p]) => (
            <div key={cls} style={{ marginBottom: 8 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--text-dim)", marginBottom: 3 }}>
                <span className="mono">{cls}</span>
                <span className="mono">{(p * 100).toFixed(1)}%</span>
              </div>
              <div style={{ height: 6, background: "var(--panel-raised)", borderRadius: 4, overflow: "hidden" }}>
                <div style={{
                  width: `${p * 100}%`, height: "100%",
                  background: cls === "NORMAL" ? "var(--safe)" : "var(--danger)",
                  transition: "width 0.4s ease",
                }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
