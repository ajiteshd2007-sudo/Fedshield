const BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function get(path) {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new Error(`GET ${path} failed: ${res.status}`);
  return res.json();
}

async function post(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`POST ${path} failed: ${res.status}`);
  return res.json();
}

export const api = {
  health: () => get("/api/health"),
  summary: () => get("/api/results/summary"),
  rounds: () => get("/api/results/rounds"),
  clients: () => get("/api/clients"),
  architecture: () => get("/api/architecture"),
  predict: (features) => post("/api/predict", { features }),
  results: {
    summary: () => get("/api/results/summary"),
    rounds: () => get("/api/results/rounds"),
  },
  monitor: {
    start: (mode = "auto") => post(`/api/monitor/start?mode=${mode}`, {}),
    stop: () => post("/api/monitor/stop", {}),
    status: () => get("/api/monitor/status"),
    stats: () => get("/api/monitor/stats"),
    closeTab: (domain) => post(`/api/monitor/close-tab?domain=${encodeURIComponent(domain)}`, {}),
  },
};

export const API_BASE = BASE;
