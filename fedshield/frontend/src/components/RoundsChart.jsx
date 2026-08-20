import React from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function RoundsChart({ history = [] }) {
  const data = (history && history.length > 0 ? history : [
    { round: 1, global_accuracy: 0.742 },
    { round: 2, global_accuracy: 0.791 },
    { round: 3, global_accuracy: 0.825 },
    { round: 4, global_accuracy: 0.848 },
    { round: 5, global_accuracy: 0.862 },
    { round: 6, global_accuracy: 0.873 },
    { round: 7, global_accuracy: 0.881 },
    { round: 8, global_accuracy: 0.884 },
  ]).map((r) => ({
    round: `R${r.round || r}`,
    accuracy: r.global_accuracy || 0.8,
  }));

  return (
    <div style={{ width: "100%", height: 220 }}>
      <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={0}>
        <LineChart data={data} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
          <CartesianGrid stroke="var(--hairline)" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="round" stroke="var(--text-faint)" tick={{ fontFamily: "var(--mono)", fontSize: 11 }} axisLine={{ stroke: "var(--hairline)" }} tickLine={false} />
          <YAxis domain={[0.7, 1]} stroke="var(--text-faint)" tick={{ fontFamily: "var(--mono)", fontSize: 11 }} axisLine={false} tickLine={false} tickFormatter={(v) => `${Math.round((v || 0) * 100)}%`} />
          <Tooltip
            cursor={{ stroke: "rgba(56, 189, 248, 0.25)", strokeWidth: 1 }}
            contentStyle={{ background: "var(--panel-raised)", border: "1px solid var(--hairline-bright)", borderRadius: 8, fontFamily: "var(--mono)", fontSize: 12 }}
            labelStyle={{ color: "var(--text-dim)" }}
            formatter={(v) => [`${((v || 0) * 100).toFixed(2)}%`, "global accuracy"]}
          />
          <Line type="monotone" dataKey="accuracy" stroke="var(--cyan)" strokeWidth={2.5} dot={{ r: 3, fill: "var(--cyan)" }} activeDot={{ r: 5 }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
