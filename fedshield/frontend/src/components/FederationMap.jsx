import React from "react";

// Signature element: organizations arranged around a central FedAvg
// aggregator. Dashed lines pulse INWARD (weight updates flowing to the
// server) and a faint solid ring pulses OUTWARD after aggregation (the
// new global model going back out) -- raw traffic is drawn nowhere,
// which is the point.
export default function FederationMap({ clients = [], round = 0, totalRounds = 8 }) {
  const cx = 260, cy = 220, r = 150;
  const n = Math.max(clients.length, 1);
  const nodes = clients.map((c, i) => {
    const angle = (-90 + (360 / n) * i) * (Math.PI / 180);
    return {
      ...c,
      x: cx + r * Math.cos(angle),
      y: cy + r * Math.sin(angle),
    };
  });

  return (
    <div style={{ position: "relative" }}>
      <svg viewBox="0 0 520 440" width="100%" height="auto" style={{ maxHeight: 440 }}>
        <defs>
          <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="var(--cyan)" stopOpacity="0.35" />
            <stop offset="100%" stopColor="var(--cyan)" stopOpacity="0" />
          </radialGradient>
        </defs>

        {nodes.map((node, i) => (
          <g key={node.client_id}>
            <line
              x1={node.x} y1={node.y} x2={cx} y2={cy}
              stroke="var(--hairline-bright)" strokeWidth="1.5"
              strokeDasharray="4 6"
              style={{ animation: `pulse-dash 1.4s linear infinite`, animationDelay: `${i * 0.12}s` }}
            />
          </g>
        ))}

        <circle cx={cx} cy={cy} r={60} fill="url(#coreGlow)" />
        <circle cx={cx} cy={cy} r={34} fill="var(--panel-raised)" stroke="var(--cyan)" strokeWidth="1.5"
          style={{ animation: "pulse-node 2.4s ease-in-out infinite" }} />
        <text x={cx} y={cy - 4} textAnchor="middle" fill="var(--cyan)" fontFamily="var(--mono)" fontSize="10" fontWeight="700">FedAvg</text>
        <text x={cx} y={cy + 10} textAnchor="middle" fill="var(--text-dim)" fontFamily="var(--mono)" fontSize="9">
          round {round}/{totalRounds}
        </text>

        {nodes.map((node) => (
          <g key={node.client_id} style={{ animation: "fade-up 0.5s ease both" }}>
            <circle cx={node.x} cy={node.y} r={26} fill="var(--panel)" stroke="var(--hairline-bright)" strokeWidth="1.5" />
            <text x={node.x} y={node.y - 3} textAnchor="middle" fill="var(--text)" fontFamily="var(--mono)" fontSize="9" fontWeight="600">
              {node.client_id.replace("client_", "org ").toUpperCase()}
            </text>
            <text x={node.x} y={node.y + 9} textAnchor="middle" fill="var(--text-faint)" fontFamily="var(--mono)" fontSize="7.5">
              {node.n_samples ? `${node.n_samples} flows` : "local data"}
            </text>
          </g>
        ))}
      </svg>
      <p style={{ fontFamily: "var(--mono)", fontSize: 11, color: "var(--text-faint)", textAlign: "center", marginTop: -8 }}>
        only model weights cross this boundary — raw traffic never leaves an organization
      </p>
    </div>
  );
}
