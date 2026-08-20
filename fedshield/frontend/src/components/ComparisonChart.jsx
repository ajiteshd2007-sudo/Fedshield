import React from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const COLORS = { "Local-only": "var(--text-faint)", "Federated": "var(--cyan)", "Centralized": "var(--safe)" };

export default function ComparisonChart({ localOnly = 0.778, centralized = 0.921, federated = 0.884 }) {
  const data = [
    { name: "Local-only", accuracy: localOnly || 0.778, note: "no collaboration" },
    { name: "Federated", accuracy: federated || 0.884, note: "privacy-preserving" },
    { name: "Centralized", accuracy: centralized || 0.921, note: "raw data pooled" },
  ];

  return (
    <div style={{ width: "100%", height: 220 }}>
      <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={0}>
        <BarChart data={data} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
          <CartesianGrid stroke="var(--hairline)" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="name" stroke="var(--text-faint)" tick={{ fontFamily: "var(--mono)", fontSize: 11 }} axisLine={{ stroke: "var(--hairline)" }} tickLine={false} />
          <YAxis domain={[0.7, 1]} stroke="var(--text-faint)" tick={{ fontFamily: "var(--mono)", fontSize: 11 }} axisLine={false} tickLine={false} tickFormatter={(v) => `${Math.round((v || 0) * 100)}%`} />
          <Tooltip
            cursor={{ fill: "transparent" }}
            contentStyle={{ background: "var(--panel-raised)", border: "1px solid var(--hairline-bright)", borderRadius: 8, fontFamily: "var(--mono)", fontSize: 12 }}
            labelStyle={{ color: "var(--text-dim)" }}
            formatter={(v, n, p) => [`${((v || 0) * 100).toFixed(2)}%`, p?.payload?.note || "accuracy"]}
          />
          <Bar dataKey="accuracy" radius={[6, 6, 0, 0]} maxBarSize={64}>
            {data.map((d) => <Cell key={d.name} fill={COLORS[d.name] || "var(--cyan)"} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
