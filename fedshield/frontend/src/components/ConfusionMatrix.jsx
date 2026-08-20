import React from "react";

export default function ConfusionMatrix({ matrix, classNames }) {
  if (!matrix) return null;
  const max = Math.max(...matrix.flat());

  return (
    <div>
      <div style={{ display: "grid", gridTemplateColumns: `70px repeat(${classNames.length}, 1fr)`, gap: 4 }}>
        <div />
        {classNames.map((c) => (
          <div key={c} className="mono" style={{ fontSize: 10, color: "var(--text-faint)", textAlign: "center" }}>{c}</div>
        ))}
        {matrix.map((row, i) => (
          <React.Fragment key={i}>
            <div className="mono" style={{ fontSize: 10, color: "var(--text-faint)", display: "flex", alignItems: "center" }}>{classNames[i]}</div>
            {row.map((val, j) => {
              const intensity = val / max;
              const isDiag = i === j;
              return (
                <div
                  key={j}
                  style={{
                    aspectRatio: "1.4",
                    borderRadius: 6,
                    display: "flex", alignItems: "center", justifyContent: "center",
                    background: isDiag
                      ? `rgba(52, 211, 153, ${0.15 + intensity * 0.6})`
                      : `rgba(248, 113, 113, ${0.08 + intensity * 0.55})`,
                    border: "1px solid var(--hairline)",
                  }}
                >
                  <span className="mono" style={{ fontSize: 13, fontWeight: 600, color: "var(--text)" }}>{val}</span>
                </div>
              );
            })}
          </React.Fragment>
        ))}
      </div>
      <p style={{ fontSize: 11, color: "var(--text-faint)", marginTop: 10 }}>rows = actual, columns = predicted, on the federated global model</p>
    </div>
  );
}
