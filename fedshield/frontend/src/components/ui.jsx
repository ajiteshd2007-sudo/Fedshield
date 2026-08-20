import React from "react";

export function Panel({ title, eyebrow, right, children, style }) {
  return (
    <div
      className="glass-panel"
      style={{
        padding: "20px 22px",
        position: "relative",
        overflow: "hidden",
        ...style,
      }}
    >
      {(title || right) && (
        <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", marginBottom: 16 }}>
          <div>
            {eyebrow && (
              <div className="mono" style={{ fontSize: 10, fontWeight: 700, letterSpacing: "0.12em", textTransform: "uppercase", color: "var(--cyan)", marginBottom: 4 }}>
                {eyebrow}
              </div>
            )}
            {title && <h3 style={{ fontSize: 15, color: "var(--text)", fontWeight: 800 }}>{title}</h3>}
          </div>
          {right}
        </div>
      )}
      {children}
    </div>
  );
}

export function StatCard({ label, value, sub, tone = "cyan" }) {
  const color = { cyan: "var(--cyan)", safe: "var(--safe)", warn: "var(--warn)", danger: "var(--danger)", text: "var(--text)" }[tone];
  return (
    <div className="glass-panel" style={{ padding: "16px 18px" }}>
      <div className="mono" style={{ fontSize: 10, fontWeight: 700, letterSpacing: "0.08em", textTransform: "uppercase", color: "var(--text-faint)", marginBottom: 8 }}>
        {label}
      </div>
      <div className="mono" style={{ fontSize: 28, fontWeight: 800, color, lineHeight: 1 }}>{value}</div>
      {sub && <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 6 }}>{sub}</div>}
    </div>
  );
}

export function SeverityBadge({ severity }) {
  const map = {
    none: { color: "var(--safe)", bg: "var(--safe-dim)", label: "normal" },
    low: { color: "var(--warn)", bg: "var(--warn-dim)", label: "low" },
    medium: { color: "var(--warn)", bg: "var(--warn-dim)", label: "medium" },
    high: { color: "var(--danger)", bg: "var(--danger-dim)", label: "high" },
  };
  const s = map[severity] || map.none;
  return (
    <span className="badge" style={{ color: s.color, background: s.bg, borderColor: "#1A1A1A" }}>
      <span className="dot" style={{ background: s.color }} /> {s.label}
    </span>
  );
}
