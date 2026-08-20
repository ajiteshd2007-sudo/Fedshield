import React, { useState, useEffect, useRef } from "react";
import { api, API_BASE } from "../api";
import { Panel } from "./ui";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";

// ── Solution banner ──────────────────────────────────────────────────────
function SolutionBox({ solution }) {
  const [expanded, setExpanded] = useState(false);
  if (!solution) return null;
  const lines = solution.split("\n");
  const title = lines[0];
  const body  = lines.slice(1);
  return (
    <div style={{
      marginTop: 10,
      border: "1px solid var(--warn)",
      borderRadius: 6,
      overflow: "hidden",
      fontSize: 9.5,
      fontFamily: "var(--mono)",
    }}>
      <button
        onClick={() => setExpanded(e => !e)}
        style={{
          width: "100%",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          padding: "7px 10px",
          background: "rgba(251,191,36,0.12)",
          border: "none",
          cursor: "pointer",
          color: "var(--warn)",
          fontFamily: "var(--mono)",
          fontWeight: "bold",
          fontSize: 9.5,
          textAlign: "left",
        }}
      >
        <span>🛠 {title}</span>
        <span style={{ fontSize: 10 }}>{expanded ? "▲" : "▼"}</span>
      </button>
      {expanded && (
        <div style={{
          padding: "8px 10px",
          background: "rgba(251,191,36,0.05)",
          color: "var(--text-dim)",
          lineHeight: 1.6,
        }}>
          {body.map((line, i) => (
            <div key={i} style={{ marginBottom: 2 }}>{line}</div>
          ))}
        </div>
      )}
    </div>
  );
}

// ── Real-Time Traffic Graph Component ─────────────────────────────────────
function RealtimeTrafficChart({ data }) {
  if (!data || data.length === 0) {
    return (
      <div style={{ height: 120, display: "flex", alignItems: "center", justifyContent: "center", color: "var(--text-faint)", fontSize: 11, fontFamily: "var(--mono)" }}>
        Waiting for stream activity to plot live throughput...
      </div>
    );
  }

  return (
    <div style={{ width: "100%", height: 130 }}>
      <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={0}>
        <AreaChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
          <defs>
            <linearGradient id="colorNormal" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="var(--safe)" stopOpacity={0.4} />
              <stop offset="95%" stopColor="var(--safe)" stopOpacity={0.0} />
            </linearGradient>
            <linearGradient id="colorThreat" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="var(--danger)" stopOpacity={0.5} />
              <stop offset="95%" stopColor="var(--danger)" stopOpacity={0.0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="var(--hairline)" strokeDasharray="2 2" vertical={false} />
          <XAxis dataKey="time" stroke="var(--text-faint)" tick={{ fontFamily: "var(--mono)", fontSize: 9 }} axisLine={{ stroke: "var(--hairline)" }} tickLine={false} />
          <YAxis stroke="var(--text-faint)" tick={{ fontFamily: "var(--mono)", fontSize: 9 }} axisLine={false} tickLine={false} allowDecimals={false} />
          <Tooltip
            contentStyle={{ background: "var(--panel-raised)", border: "1px solid var(--hairline-bright)", borderRadius: 6, fontFamily: "var(--mono)", fontSize: 11 }}
            labelStyle={{ color: "var(--text-dim)", marginBottom: 2 }}
          />
          <Area type="monotone" dataKey="Normal" stroke="var(--safe)" fillOpacity={1} fill="url(#colorNormal)" strokeWidth={2} />
          <Area type="monotone" dataKey="Threats" stroke="var(--danger)" fillOpacity={1} fill="url(#colorThreat)" strokeWidth={2} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function LiveMonitor() {
  const [active, setActive]                   = useState(false);
  const [mode, setMode]                       = useState("idle");
  const [stats, setStats]                     = useState({
    total_flows: 0,
    threats_detected: 0,
    attack_breakdown: { DoS: 0, PortScan: 0, BruteForce: 0, Botnet: 0, WebAttack: 0 },
  });
  const [flows, setFlows]                     = useState([]);
  const [chartData, setChartData]             = useState([]);
  const [selectedFlow, setSelectedFlow]       = useState(null);
  const [scapyAvailable, setScapyAvailable]   = useState(false);
  const [error, setError]                     = useState(null);
  const [selectedModeOption, setSelectedModeOption] = useState("browser");
  const [blockedIPs, setBlockedIPs]           = useState({});
  const [showChart, setShowChart]             = useState(true);

  const eventSourceRef   = useRef(null);
  const statsIntervalRef = useRef(null);
  const flowsRef         = useRef([]);
  const timeBucketsRef   = useRef({});

  // ── init ─────────────────────────────────────────────────────────────────
  useEffect(() => {
    checkStatus();
    return () => { stopSSE(); stopStatsPolling(); };
  }, []);

  const checkStatus = async () => {
    try {
      const res = await api.monitor.status();
      setActive(res.active);
      setMode(res.mode);
      setScapyAvailable(res.scapy_available);
      if (res.active) { startSSE(); startStatsPolling(); }
    } catch (err) {
      setError("Failed to connect to FedShield backend API.");
    }
  };

  // ── stats polling ─────────────────────────────────────────────────────────
  const startStatsPolling = () => {
    stopStatsPolling();
    fetchStats();
    statsIntervalRef.current = setInterval(fetchStats, 1500);
  };
  const stopStatsPolling = () => {
    if (statsIntervalRef.current) { clearInterval(statsIntervalRef.current); statsIntervalRef.current = null; }
  };
  const fetchStats = async () => {
    try { setStats(await api.monitor.stats()); } catch {}
  };

  // ── SSE ───────────────────────────────────────────────────────────────────
  const startSSE = () => {
    stopSSE();
    const sse = new EventSource(`${API_BASE}/api/stream/live`);
    eventSourceRef.current = sse;
    sse.onmessage = (e) => {
      try {
        const flow = JSON.parse(e.data);
        const now = flow.timestamp;
        const isDup = flowsRef.current.some(
          f => f.src === flow.src && f.dst === flow.dst && Math.abs(f.timestamp - now) < 0.5
        );
        if (isDup) return;
        
        flowsRef.current = [flow, ...flowsRef.current].slice(0, 200);
        setFlows([...flowsRef.current]);

        // Update real-time graph dataset
        const timeSec = Math.floor(now / 2) * 2;
        const timeStr = new Date(timeSec * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        
        if (!timeBucketsRef.current[timeStr]) {
          timeBucketsRef.current[timeStr] = { time: timeStr, Normal: 0, Threats: 0 };
        }
        if (flow.prediction === "ATTACK") {
          timeBucketsRef.current[timeStr].Threats += 1;
        } else {
          timeBucketsRef.current[timeStr].Normal += 1;
        }

        const sortedChart = Object.values(timeBucketsRef.current).slice(-20);
        setChartData(sortedChart);

      } catch {}
    };
    sse.onerror = () => {};
  };
  const stopSSE = () => {
    if (eventSourceRef.current) { eventSourceRef.current.close(); eventSourceRef.current = null; }
  };

  // ── actions ───────────────────────────────────────────────────────────────
  const toggleBlockIP = (ip) => setBlockedIPs(prev => ({ ...prev, [ip]: !prev[ip] }));

  const exportFlowsCSV = () => {
    if (!flows.length) return;
    let csv = "Timestamp,Protocol,Website/Process,Source,Destination,Prediction,Attack Type,Confidence\n";
    flows.forEach(f => {
      csv += `"${new Date(f.timestamp * 1000).toISOString()}","${f.protocol}","${f.domain || ""}","${f.src}","${f.dst}","${f.prediction}","${f.attack_type || ""}","${(f.confidence * 100).toFixed(1)}%"\n`;
    });
    const url  = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8;" }));
    const link = document.createElement("a");
    link.href     = url;
    link.download = `fedshield_logs_${Date.now()}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleStart = async () => {
    setError(null);
    try {
      const res = await api.monitor.start(selectedModeOption);
      setActive(true); setMode(res.mode);
      flowsRef.current = [];
      timeBucketsRef.current = {};
      setFlows([]);
      setChartData([]);
      startSSE(); startStatsPolling();
    } catch (err) { setError(err.message || "Failed to start monitoring."); }
  };

  const handleStop = async () => {
    setError(null);
    try {
      await api.monitor.stop();
      setActive(false); setMode("idle");
      stopSSE(); stopStatsPolling();
    } catch { setError("Failed to stop monitoring."); }
  };

  const threatRate = stats.total_flows > 0
    ? ((stats.threats_detected / stats.total_flows) * 100).toFixed(1) : "0.0";

  // ── mode label ────────────────────────────────────────────────────────────
  const modeLabel = {
    browser: "🌐 BROWSER",
    app:     "📡 APP TRACKING",
    real:    "🔬 REAL CAPTURE",
    simulation: "🧪 SIMULATION",
    idle:    "INACTIVE",
  }[mode] ?? mode.toUpperCase();

  const websiteColLabel = mode === "app" ? "Process / Website" : "Website URL";

  return (
    <Panel eyebrow="Live intrusion detection" title="Real-Time Network Traffic Monitor">
      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>

        {/* ── Status bar ─────────────────────────────────────────────────── */}
        <div style={{
          display: "flex", alignItems: "center", justifyContent: "space-between",
          flexWrap: "wrap", padding: "12px 16px",
          background: "var(--panel-raised)", border: "1px solid var(--hairline)",
          borderRadius: 8, gap: 12,
        }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <span className="dot" style={{
              width: 10, height: 10,
              background: active ? "var(--safe)" : "var(--text-faint)",
              boxShadow: active ? "0 0 10px var(--safe)" : "none",
              animation: active ? "pulse-node 2s infinite" : "none",
            }} />
            <span className="mono" style={{ fontSize: 13, fontWeight: 600 }}>
              {active ? `MONITOR ACTIVE · ${modeLabel} MODE` : "MONITOR INACTIVE"}
            </span>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            {!active && (
              <select
                value={selectedModeOption}
                onChange={e => setSelectedModeOption(e.target.value)}
                style={{
                  fontFamily: "var(--mono)", fontSize: 12, padding: "5px 10px",
                  borderRadius: 5, background: "var(--void)",
                  border: "1px solid var(--hairline)", color: "var(--text)", outline: "none",
                }}
              >
                <option value="browser">🌐 Browser Tracking (All Tabs)</option>
                <option value="app">📡 App Tracking (Non-Browser Apps)</option>
                <option value="simulation">🧪 Simulation Mode</option>
                <option value="real">🔬 Real Capture (Admin Required)</option>
              </select>
            )}

            {!active ? (
              <button onClick={handleStart} style={{
                fontFamily: "var(--mono)", fontSize: 12, fontWeight: 600,
                padding: "6px 14px", borderRadius: 5,
                background: "var(--cyan)", color: "#03181c", border: "none", cursor: "pointer",
              }}>Start Monitoring</button>
            ) : (
              <button onClick={handleStop} style={{
                fontFamily: "var(--mono)", fontSize: 12, fontWeight: 600,
                padding: "6px 14px", borderRadius: 5,
                background: "var(--danger)", color: "white", border: "none", cursor: "pointer",
              }}>Stop Monitoring</button>
            )}

            <button
              onClick={() => setShowChart(!showChart)}
              style={{
                fontFamily: "var(--mono)", fontSize: 12, fontWeight: 600,
                padding: "6px 12px", borderRadius: 5,
                background: "var(--panel-raised)", color: "var(--text-dim)",
                border: "1px solid var(--hairline)", cursor: "pointer",
              }}
            >
              {showChart ? "Hide Graph" : "Show Graph"}
            </button>

            {flows.length > 0 && (
              <button onClick={exportFlowsCSV} style={{
                fontFamily: "var(--mono)", fontSize: 12, fontWeight: 600,
                padding: "6px 14px", borderRadius: 5,
                background: "var(--panel-raised)", color: "var(--cyan)",
                border: "1px solid var(--cyan)", cursor: "pointer",
              }}>📥 Export CSV</button>
            )}
          </div>
        </div>

        {/* ── Mode description chip ──────────────────────────────────────── */}
        {active && (
          <div style={{
            fontFamily: "var(--mono)", fontSize: 10, color: "var(--text-dim)",
            padding: "6px 12px", background: "var(--void)",
            border: "1px solid var(--hairline)", borderRadius: 6,
          }}>
            {mode === "browser" && "🌐 Tracking all browser tabs (active + background) via real-time connection monitoring."}
            {mode === "app"     && "📡 Monitoring all internet-connected applications except browsers. Each row shows the process name and its remote endpoint."}
            {mode === "real"    && "🔬 Raw packet capture mode — sniffing live network traffic at the packet level."}
            {mode === "simulation" && "🧪 Synthetic traffic simulation — generating realistic flow data for demonstration."}
          </div>
        )}

        {error && (
          <div style={{ color: "var(--danger)", fontSize: 12, fontFamily: "var(--mono)" }}>
            ⚠️ {error}
          </div>
        )}

        {/* ── Stats ─────────────────────────────────────────────────────── */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))", gap: 12 }}>
          {[
            { label: "Total Flows",      val: stats.total_flows,      color: "var(--text)" },
            { label: "Threats Detected", val: stats.threats_detected,  color: stats.threats_detected > 0 ? "var(--danger)" : "var(--text)" },
            { label: "Threat Rate",      val: `${threatRate}%`,        color: stats.threats_detected > 0 ? "var(--danger)" : "var(--safe)" },
          ].map(({ label, val, color }) => (
            <div key={label} style={{ padding: 12, background: "var(--panel-raised)", borderRadius: 8, border: "1px solid var(--hairline)" }}>
              <div className="mono" style={{ fontSize: 9, color: "var(--text-faint)", textTransform: "uppercase" }}>{label}</div>
              <div className="mono" style={{ fontSize: 20, fontWeight: 700, marginTop: 4, color }}>{val}</div>
            </div>
          ))}
          <div style={{
            padding: 12, background: "var(--panel-raised)", borderRadius: 8,
            border: "1px solid var(--hairline)", gridColumn: "span 2",
          }}>
            <div className="mono" style={{ fontSize: 9, color: "var(--text-faint)", textTransform: "uppercase", marginBottom: 6 }}>Threat Distribution</div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              {Object.entries(stats.attack_breakdown).map(([atk, count]) => (
                <div key={atk} className="mono" style={{
                  fontSize: 10, padding: "2px 6px", borderRadius: 4,
                  background: count > 0 ? "var(--danger-dim)" : "var(--void)",
                  border: `1px solid ${count > 0 ? "var(--danger)" : "var(--hairline)"}`,
                  color: count > 0 ? "var(--danger)" : "var(--text-dim)",
                }}>
                  {atk}: {count}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* ── Real-Time Live Traffic & Threat Spike Area Graph ──────────── */}
        {showChart && (
          <div style={{
            padding: 12, background: "var(--panel-raised)", borderRadius: 8,
            border: "1px solid var(--hairline)",
          }}>
            <div className="mono" style={{ fontSize: 10, fontWeight: 600, color: "var(--text-dim)", marginBottom: 6, display: "flex", justifyContent: "space-between" }}>
              <span>LIVE NETWORK THROUGHPUT & THREAT SPIKES</span>
              <span style={{ fontSize: 9, color: "var(--text-faint)" }}>
                🟢 Normal Flows &nbsp;|&nbsp; 🔴 Threat Spikes
              </span>
            </div>
            <RealtimeTrafficChart data={chartData} />
          </div>
        )}

        {/* ── Flow table + details ───────────────────────────────────────── */}
        <div style={{ display: "grid", gridTemplateColumns: "3fr 2fr", gap: 14, minHeight: 320 }}>

          {/* Flow table container - NO horizontal scroll */}
          <div style={{
            background: "var(--void)", borderRadius: 8,
            border: "1px solid var(--hairline)", maxHeight: 430, overflowY: "auto", overflowX: "hidden",
          }}>
            {flows.length === 0 ? (
              <div style={{
                display: "flex", height: "100%", alignItems: "center", justifyContent: "center",
                color: "var(--text-faint)", fontFamily: "var(--mono)", fontSize: 12,
              }}>
                {active ? "Waiting for network traffic…" : "Start monitor to capture traffic"}
              </div>
            ) : (
              <table style={{ width: "100%", tableLayout: "fixed", borderCollapse: "collapse", fontSize: 10.5, fontFamily: "var(--mono)" }}>
                <colgroup>
                  <col style={{ width: "15%" }} />
                  <col style={{ width: "8%" }} />
                  <col style={{ width: "32%" }} />
                  <col style={{ width: "17%" }} />
                  <col style={{ width: "17%" }} />
                  <col style={{ width: "11%" }} />
                </colgroup>
                <thead>
                  <tr style={{ background: "var(--panel-raised)", borderBottom: "1px solid var(--hairline)", position: "sticky", top: 0, zIndex: 1 }}>
                    {[
                      { name: "Time", align: "left" },
                      { name: "Proto", align: "left" },
                      { name: websiteColLabel, align: "left" },
                      { name: "Source", align: "left" },
                      { name: "Destination", align: "left" },
                      { name: "Prediction", align: "left" },
                    ].map(h => (
                      <th key={h.name} style={{ padding: "6px 5px", textAlign: h.align, color: "var(--text-dim)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {h.name}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {flows.map((flow, idx) => {
                    const isThreat   = flow.prediction === "ATTACK";
                    const isSelected = selectedFlow && selectedFlow.timestamp === flow.timestamp && selectedFlow.src === flow.src;
                    const rowBg = isThreat
                      ? "rgba(248,113,113,0.08)"
                      : isSelected ? "rgba(34,211,238,0.06)" : "transparent";
                    const predColor = isThreat ? "var(--danger)" : "var(--safe)";
                    
                    const displayUrl = flow.domain || "—";
                    
                    return (
                      <tr
                        key={idx}
                        onClick={() => setSelectedFlow(flow)}
                        style={{ background: rowBg, borderBottom: "1px solid var(--hairline)", cursor: "pointer", transition: "background 0.15s" }}
                        className="live-flow-row"
                      >
                        <td style={{ padding: "6px 5px", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                          {new Date(flow.timestamp * 1000).toLocaleTimeString()}
                        </td>
                        <td style={{ padding: "6px 5px", color: "var(--text-dim)", overflow: "hidden", textOverflow: "ellipsis" }}>
                          {flow.protocol}
                        </td>
                        <td style={{
                          padding: "6px 5px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap",
                          color: isThreat ? "var(--danger)" : "var(--cyan)", fontWeight: isThreat ? 600 : 400,
                        }} title={displayUrl}>
                          {displayUrl}
                        </td>
                        <td style={{ padding: "6px 5px", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }} title={flow.src}>
                          {flow.src}
                        </td>
                        <td style={{ padding: "6px 5px", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }} title={flow.dst}>
                          {flow.dst}
                        </td>
                        <td style={{ padding: "6px 5px", fontWeight: "bold", color: predColor, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {isThreat ? (flow.attack_type || "ATTACK") : "NORMAL"}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>

          {/* Flow details panel */}
          <div style={{
            background: "var(--panel-raised)", borderRadius: 8,
            border: "1px solid var(--hairline)", padding: 12,
            maxHeight: 430, overflowY: "auto", display: "flex", flexDirection: "column",
          }}>
            <h4 style={{ fontSize: 12, color: "var(--text)", marginBottom: 10, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span>Flow Details</span>
              {selectedFlow && (
                <span className="badge" style={{
                  color:       selectedFlow.prediction === "ATTACK" ? "var(--danger)" : "var(--safe)",
                  borderColor: selectedFlow.prediction === "ATTACK" ? "var(--danger)" : "var(--safe)",
                  background:  selectedFlow.prediction === "ATTACK" ? "var(--danger-dim)" : "var(--safe-dim)",
                }}>
                  {selectedFlow.prediction}
                </span>
              )}
            </h4>

            {!selectedFlow ? (
              <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", color: "var(--text-faint)", fontFamily: "var(--mono)", fontSize: 11, textAlign: "center" }}>
                Select a flow row to inspect feature vectors and prediction details
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 10, fontSize: 11, fontFamily: "var(--mono)" }}>

                {/* Threat banner */}
                {selectedFlow.prediction === "ATTACK" && (
                  <div style={{
                    padding: "8px 12px", background: "var(--danger-dim)",
                    border: "1px solid var(--danger)", borderRadius: 6,
                    color: "var(--danger)", fontWeight: "bold", fontSize: 12,
                    textAlign: "center", textTransform: "uppercase", letterSpacing: "0.05em",
                    boxShadow: "0 0 10px rgba(248,113,113,0.2)",
                  }}>
                    ⚠️ THREAT DETECTED: {selectedFlow.attack_type || "ATTACK"}
                  </div>
                )}

                {/* Basic info grid */}
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, borderBottom: "1px solid var(--hairline)", paddingBottom: 8 }}>
                  <div><span style={{ color: "var(--text-dim)" }}>Proto:</span> {selectedFlow.protocol}</div>
                  <div><span style={{ color: "var(--text-dim)" }}>Confidence:</span> {(selectedFlow.confidence * 100).toFixed(1)}%</div>
                  <div style={{ gridColumn: "span 2" }}>
                    <span style={{ color: "var(--text-dim)" }}>Website URL:</span>{" "}
                    <a href={selectedFlow.domain} target="_blank" rel="noreferrer" style={{ color: "var(--cyan)", textDecoration: "underline" }}>
                      {selectedFlow.domain}
                    </a>
                  </div>
                  {selectedFlow.process && (
                    <div style={{ gridColumn: "span 2" }}>
                      <span style={{ color: "var(--text-dim)" }}>Process:</span>{" "}
                      <span style={{ color: "var(--cyan)" }}>{selectedFlow.process}</span>
                    </div>
                  )}
                  <div style={{ gridColumn: "span 2" }}><span style={{ color: "var(--text-dim)" }}>Src:</span> {selectedFlow.src}</div>
                  <div style={{ gridColumn: "span 2" }}><span style={{ color: "var(--text-dim)" }}>Dst:</span> {selectedFlow.dst}</div>
                </div>

                {/* Feature subset */}
                <div style={{ fontSize: 10 }}>
                  <div style={{ color: "var(--cyan)", fontWeight: "bold", marginBottom: 6 }}>Extracted Features (Subset):</div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 4, maxHeight: 160, overflowY: "auto", paddingRight: 4 }}>
                    {Object.entries(selectedFlow.features || {}).slice(0, 16).map(([key, val]) => (
                      <div key={key} style={{ display: "flex", justifyContent: "space-between", borderBottom: "1px dotted var(--hairline)", paddingBottom: 2 }}>
                        <span style={{ color: "var(--text-dim)" }}>{key}</span>
                        <span>{typeof val === "number" ? (val % 1 === 0 ? val : val.toFixed(2)) : val}</span>
                      </div>
                    ))}
                    {Object.keys(selectedFlow.features || {}).length > 16 && (
                      <div style={{ color: "var(--text-faint)", textAlign: "center", fontSize: 9, marginTop: 4 }}>
                        +{Object.keys(selectedFlow.features).length - 16} more features
                      </div>
                    )}
                  </div>
                </div>

                {/* ── Common Solution (shown when threat is detected) ─────── */}
                {selectedFlow.prediction === "ATTACK" && (
                  <SolutionBox solution={selectedFlow.solution} />
                )}

                {/* ── IDPS Mitigation Panel ─────────────────────────────── */}
                <div style={{ marginTop: 6, borderTop: "1px solid var(--hairline)", paddingTop: 10, display: "flex", flexDirection: "column", gap: 6 }}>
                  <div style={{
                    color: selectedFlow.prediction === "ATTACK" ? "var(--warn)" : "var(--safe)",
                    fontWeight: "bold", fontSize: 10, display: "flex", alignItems: "center", gap: 4,
                  }}>
                    🛡️ IDPS MITIGATION STATUS
                  </div>

                  {selectedFlow.prediction === "ATTACK" ? (() => {
                    const attackerIp = selectedFlow.attack_type === "Botnet"
                      ? selectedFlow.dst.split(":")[0]
                      : selectedFlow.src.split(":")[0];
                    const isBlocked = blockedIPs[attackerIp];
                    return (
                      <div style={{
                        background: isBlocked ? "rgba(52,211,153,0.08)" : "rgba(251,191,36,0.08)",
                        border: `1px solid ${isBlocked ? "var(--safe)" : "var(--warn)"}`,
                        padding: 8, borderRadius: 6, fontSize: 9.5,
                      }}>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                          <span style={{ color: "var(--text-dim)" }}>Action:</span>
                          <span style={{ fontWeight: "bold", color: isBlocked ? "var(--safe)" : "var(--warn)" }}>
                            {isBlocked ? "🔒 FIREWALL BLOCK ACTIVE" : "⚠️ MITIGATION PENDING"}
                          </span>
                        </div>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                          <span style={{ color: "var(--text-dim)" }}>Target IP:</span>
                          <span style={{ color: "var(--text)" }}>{attackerIp}</span>
                        </div>
                        {isBlocked && (
                          <div style={{
                            background: "var(--void)", padding: 6, borderRadius: 4,
                            color: "var(--text-dim)", fontSize: 8.5, lineHeight: 1.3,
                            border: "1px solid var(--hairline)", wordBreak: "break-all", marginBottom: 6,
                          }}>
                            netsh advfirewall firewall add rule name="FedShield Block {attackerIp}" dir=in action=block remoteip={attackerIp}
                          </div>
                        )}
                        {!isBlocked && (
                          <p style={{ color: "var(--text-faint)", fontSize: 8.5, marginBottom: 6, lineHeight: 1.3 }}>
                            Threat detected. Click below to deploy a Windows Firewall block rule.
                          </p>
                        )}
                        <button
                          onClick={() => toggleBlockIP(attackerIp)}
                          style={{
                            width: "100%", padding: "4px 8px", borderRadius: 4,
                            background: isBlocked ? "rgba(248,113,113,0.15)" : "var(--cyan)",
                            color:  isBlocked ? "var(--danger)" : "#03181c",
                            border: isBlocked ? "1px solid var(--danger)" : "none",
                            fontSize: 9.5, fontFamily: "var(--mono)", fontWeight: "bold",
                            cursor: "pointer", textAlign: "center",
                          }}
                        >
                          {isBlocked ? "🔓 REMOVE BLOCK RULE" : "🛡️ DEPLOY FIREWALL RULE"}
                        </button>
                      </div>
                    );
                  })() : (
                    <div style={{
                      background: "rgba(52,211,153,0.04)", border: "1px solid var(--hairline)",
                      padding: 8, borderRadius: 6, fontSize: 9.5, color: "var(--text-dim)", lineHeight: 1.3,
                    }}>
                      🟢 Connection is clean. No active threat mitigation required.
                    </div>
                  )}
                </div>

              </div>
            )}
          </div>

        </div>
      </div>
    </Panel>
  );
}
