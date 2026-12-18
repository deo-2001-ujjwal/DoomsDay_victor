import React, { useEffect, useRef, useState } from "react";
import { Play, Pause, RotateCcw, Zap, Activity } from "lucide-react";
import api from "../services/api";
import { StatusBadge } from "../components/StatusBadge";

export const LiveSimulationPage: React.FC = () => {
  const [simState, setSimState] = useState<any>(null);
  const [frame, setFrame] = useState<any>(null);
  const wsRef = useRef<WebSocket | null>(null);

  const loadState = () => {
    api.get("/knowledge/simulation/state").then((r) => setSimState(r.data)).catch(() => {});
  };

  useEffect(() => {
    loadState();
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${window.location.host}/ws/simulation`);
    ws.onmessage = (ev) => {
      try {
        setFrame(JSON.parse(ev.data));
      } catch {}
    };
    wsRef.current = ws;
    return () => {
      ws.close();
    };
  }, []);

  const sendControl = async (payload: any) => {
    const res = await api.post("/knowledge/simulation/control", payload);
    setSimState(res.data);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-bold flex items-center gap-2">
              <Activity className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
              <span>Software Live Simulation</span>
            </h1>
            <span className="px-2.5 py-0.5 rounded text-[10px] font-orbitron font-bold bg-amber-500/20 text-amber-300 border border-amber-500/40">
              SIMULATION MODE (SYNTHETIC)
            </span>
          </div>
          <p className="text-xs mt-0.5" style={{ color: "var(--text-muted)" }}>
            Reproducible Python WebSocket telemetry generator (Seed: {simState?.seed ?? 42}). Synthetic records are never confused with real measurements.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => sendControl({ action: "start" })}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold text-white cursor-pointer"
            style={{ backgroundColor: "var(--accent-primary)" }}
          >
            <Play className="w-3.5 h-3.5" />
            <span>Start</span>
          </button>
          <button
            onClick={() => sendControl({ action: "pause" })}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs hover:bg-white/5 cursor-pointer"
            style={{ borderColor: "var(--border-subtle)" }}
          >
            <Pause className="w-3.5 h-3.5" />
            <span>Pause</span>
          </button>
          <button
            onClick={() => sendControl({ action: "reset" })}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs hover:bg-white/5 cursor-pointer"
            style={{ borderColor: "var(--border-subtle)" }}
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset</span>
          </button>
          <button
            onClick={() => sendControl({ action: "inject_anomaly", target_machine_code: simState?.target_machine_code || "M-102", inject_parameter: "torque", inject_magnitude: 1.65 })}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg border border-red-500/40 bg-red-500/15 text-red-300 text-xs font-semibold cursor-pointer"
          >
            <Zap className="w-3.5 h-3.5" />
            <span>Inject Torque Spike</span>
          </button>
        </div>
      </div>

      {/* Scenario & Speed Controls */}
      {simState && (
        <div className="titan-panel rounded-xl p-4 flex flex-wrap items-center gap-4 text-xs">
          <div>
            <span className="mr-2" style={{ color: "var(--text-muted)" }}>Scenario:</span>
            <select
              value={simState.scenario}
              onChange={(e) => sendControl({ action: "configure", scenario: e.target.value })}
              className="px-2.5 py-1.5 rounded border outline-none"
              style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
            >
              {simState.available_scenarios.map((sc: string) => (
                <option key={sc} value={sc}>{sc.replace(/_/g, " ").toUpperCase()}</option>
              ))}
            </select>
          </div>

          <div>
            <span className="mr-2" style={{ color: "var(--text-muted)" }}>Target Asset:</span>
            <input
              value={simState.target_machine_code || "M-102"}
              onChange={(e) => sendControl({ action: "configure", target_machine_code: e.target.value })}
              className="w-24 px-2.5 py-1.5 rounded border font-mono-tech outline-none"
              style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
            />
          </div>

          <div>
            <span className="mr-2" style={{ color: "var(--text-muted)" }}>Speed:</span>
            {[1, 2, 5].map((sp) => (
              <button
                key={sp}
                onClick={() => sendControl({ action: "configure", speed_multiplier: sp })}
                className={`px-2 py-1 rounded border mr-1 font-mono-tech cursor-pointer ${simState.speed_multiplier === sp ? "bg-white/15" : "opacity-60"}`}
                style={{ borderColor: "var(--border-subtle)" }}
              >
                {sp}x
              </button>
            ))}
          </div>

          <div className="ml-auto font-mono-tech" style={{ color: "var(--accent-secondary)" }}>
            TICK: {frame?.tick ?? simState.tick_count} • {simState.running && !simState.paused ? "STREAMING" : simState.paused ? "PAUSED" : "IDLE"}
          </div>
        </div>
      )}

      {/* Live Stream Grid */}
      {frame ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
          {frame.machines.map((m: any) => (
            <div key={m.machine_code} className="titan-panel rounded-xl p-3.5 text-xs space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-mono-tech font-bold" style={{ color: "var(--accent-secondary)" }}>{m.machine_code}</span>
                <StatusBadge status={m.status} />
              </div>
              <div className="font-medium truncate">{m.name}</div>
              <div className="grid grid-cols-2 gap-1.5 font-mono-tech text-[11px] pt-1 border-t" style={{ borderColor: "var(--border-subtle)" }}>
                <div>Health: {m.health_score}%</div>
                <div>RPM: {m.rotational_speed}</div>
                <div>Torque: {m.torque} Nm</div>
                <div>Wear: {m.tool_wear} min</div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="titan-panel rounded-xl p-10 text-center text-xs" style={{ color: "var(--text-muted)" }}>
          Click <strong>Start</strong> above to stream live synthetic telemetry over WebSocket.
        </div>
      )}
    </div>
  );
};
