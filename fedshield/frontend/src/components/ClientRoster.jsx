import React from "react";

const LABEL_COLORS = {
  NORMAL: "var(--safe)",
  DoS: "var(--danger)",
  PortScan: "var(--warn)",
  BruteForce: "#a78bfa",
  Botnet: "#fb923c",
  WebAttack: "#f472b6",
};

export default function ClientRoster({ clients = [] }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      {clients.map((c) => {
        const total = Object.values(c.label_mix).reduce((a, b) => a + b, 0);
        return (
          <div key={c.client_id} style={{ display: "grid", gridTemplateColumns: "90px 1fr 70px", alignItems: "center", gap: 12 }}>
            <div className="mono" style={{ fontSize: 12, color: "var(--text)" }}>
              {c.client_id.replace("client_", "ORG ")}
            </div>
            <div style={{ display: "flex", height: 16, borderRadius: 4, overflow: "hidden", border: "1px solid var(--hairline)" }}>
              {Object.entries(c.label_mix).map(([label, count]) => (
                <div
                  key={label}
                  title={`${label}: ${count}`}
                  style={{ width: `${(count / total) * 100}%`, background: LABEL_COLORS[label] || "var(--text-faint)" }}
                />
              ))}
            </div>
            <div className="mono" style={{ fontSize: 11, color: "var(--text-dim)", textAlign: "right" }}>
              {total} flows
            </div>
          </div>
        );
      })}
      <div style={{ display: "flex", flexWrap: "wrap", gap: "6px 14px", marginTop: 6 }}>
        {Object.entries(LABEL_COLORS).map(([label, color]) => (
          <div key={label} style={{ display: "flex", alignItems: "center", gap: 5 }}>
            <span className="dot" style={{ background: color }} />
            <span style={{ fontSize: 11, color: "var(--text-dim)" }}>{label}</span>
          </div>
        ))}
      </div>
      <p style={{ fontSize: 11, color: "var(--text-faint)", marginTop: 2 }}>
        Non-IID by design — each organization sees a different attack mix, the way real networks do.
      </p>
    </div>
  );
}
