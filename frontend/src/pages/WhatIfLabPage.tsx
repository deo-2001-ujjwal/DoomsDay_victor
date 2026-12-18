import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { FlaskConical, RotateCcw, Save, Trash2, AlertTriangle } from "lucide-react";
import api, { formatINR } from "../services/api";
import { IntelligenceCore } from "../components/IntelligenceCore";

export const WhatIfLabPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [machines, setMachines] = useState<any[]>([]);
  const [selectedCode, setSelectedCode] = useState(searchParams.get("machine") || "M-102");
  const [baseline, setBaseline] = useState<any>(null);
  const [simParams, setSimParams] = useState({
    machine_type: "H",
    air_temperature: 303.0,
    process_temperature: 311.5,
    rotational_speed: 1320,
    torque: 64.0,
    tool_wear: 225,
  });
  const [simResult, setSimResult] = useState<any>(null);
  const [simError, setSimError] = useState("");
  const [savedScenarios, setSavedScenarios] = useState<any[]>([]);
  const [scenarioName, setScenarioName] = useState("");

  useEffect(() => {
    api.get("/machines").then((r) => setMachines(r.data)).catch(() => {});
    api.get("/ml/scenarios").then((r) => setSavedScenarios(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedCode) return;
    api
      .get(`/machines/${selectedCode}`)
      .then((r) => {
        const m = r.data.machine;
        const latest = r.data.readings?.[r.data.readings.length - 1];
        setBaseline(m);
        if (latest) {
          setSimParams({
            machine_type: m.machine_type || "M",
            air_temperature: Number(latest.air_temperature || 300),
            process_temperature: Number(latest.process_temperature || 310),
            rotational_speed: Number(latest.rotational_speed || 1500),
            torque: Number(latest.torque || 40),
            tool_wear: Number(latest.tool_wear || 50),
          });
        }
      })
      .catch(() => {});
  }, [selectedCode]);

  useEffect(() => {
    const timer = setTimeout(() => {
      setSimError("");
      api
        .post("/ml/what-if", simParams, { params: baseline ? { machine_id: baseline.id } : {} })
        .then((r) => setSimResult(r.data))
        .catch((err) => setSimError(err?.response?.data?.detail || "Invalid parameters"));
    }, 150);
    return () => clearTimeout(timer);
  }, [simParams, baseline]);

  const handleReset = () => {
    if (!selectedCode) return;
    api.get(`/machines/${selectedCode}`).then((r) => {
      const m = r.data.machine;
      const latest = r.data.readings?.[r.data.readings.length - 1];
      if (latest) {
        setSimParams({
          machine_type: m.machine_type || "M",
          air_temperature: Number(latest.air_temperature || 300),
          process_temperature: Number(latest.process_temperature || 310),
          rotational_speed: Number(latest.rotational_speed || 1500),
          torque: Number(latest.torque || 40),
          tool_wear: Number(latest.tool_wear || 50),
        });
      }
    });
  };

  const handleSave = async () => {
    if (!baseline || !simResult) return;
    const name = scenarioName.trim() || `${baseline.machine_code} Scenario (${new Date().toLocaleTimeString()})`;
    await api.post("/ml/scenarios", {
      name,
      machine_id: baseline.id,
      parameters: simParams,
      baseline_risk: baseline.failure_risk,
      simulated_risk: simResult.failure_probability,
      financial_impact_inr: simResult.financial_estimate?.expected_breakdown_loss_inr || 0,
    });
    setScenarioName("");
    const r = await api.get("/ml/scenarios");
    setSavedScenarios(r.data);
  };

  const handleDeleteScenario = async (id: number) => {
    await api.delete(`/ml/scenarios/${id}`);
    setSavedScenarios((prev) => prev.filter((s) => s.id !== id));
  };

  const baseRiskPct = baseline ? baseline.failure_risk * 100 : 0;
  const simRiskPct = simResult ? simResult.failure_probability * 100 : baseRiskPct;
  const diffPct = simRiskPct - baseRiskPct;

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <FlaskConical className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
            <span>What-If Laboratory</span>
          </h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Scenario analysis estimates model responses. It does not establish the real-world effect of operational changes.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={selectedCode}
            onChange={(e) => setSelectedCode(e.target.value)}
            className="text-xs px-3 py-2 rounded-lg border outline-none"
            style={{ backgroundColor: "var(--bg-panel)", borderColor: "var(--border-subtle)" }}
          >
            {machines.map((m) => (
              <option key={m.machine_code} value={m.machine_code}>
                {m.machine_code} — {m.name}
              </option>
            ))}
          </select>
          <button
            onClick={handleReset}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs hover:bg-white/5 cursor-pointer"
            style={{ borderColor: "var(--border-subtle)" }}
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset</span>
          </button>
        </div>
      </div>

      {/* Dual Energy Core Split-Screen */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* LEFT: Current Machine State */}
        <div className="titan-panel rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-orbitron tracking-widest" style={{ color: "var(--text-muted)" }}>
              CURRENT MACHINE STATE (READ-ONLY)
            </span>
            <span className="font-mono-tech text-xs font-bold">{baseline?.machine_code}</span>
          </div>
          <IntelligenceCore
            fleetHealth={baseline ? baseline.health_score : 85}
            availabilityPct={100}
            activeWarnings={baseline?.status === "Warning" ? 1 : 0}
            criticalAssets={baseline?.status === "Critical" ? 1 : 0}
            dataCoveragePct={100}
            compliancePct={95}
            size={190}
            label="CURRENT HEALTH"
          />
          <div className="grid grid-cols-2 gap-3 text-xs pt-2 border-t" style={{ borderColor: "var(--border-subtle)" }}>
            <div>
              <div style={{ color: "var(--text-muted)" }}>Baseline Failure Risk</div>
              <div className="font-mono-tech text-lg font-bold">{baseRiskPct.toFixed(1)}%</div>
            </div>
            <div>
              <div style={{ color: "var(--text-muted)" }}>Status</div>
              <div className="font-semibold text-sm">{baseline?.status || "-"}</div>
            </div>
          </div>
        </div>

        {/* RIGHT: Simulated Machine State */}
        <div className="titan-panel rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-orbitron tracking-widest" style={{ color: "var(--accent-secondary)" }}>
              SIMULATED VIRTUAL COPY
            </span>
            <span
              className={`font-mono-tech text-xs font-bold px-2 py-0.5 rounded ${
                diffPct > 1 ? "bg-red-500/20 text-red-400" : diffPct < -1 ? "bg-emerald-500/20 text-emerald-400" : "bg-white/10"
              }`}
            >
              {diffPct >= 0 ? `+${diffPct.toFixed(1)}` : diffPct.toFixed(1)} pp delta
            </span>
          </div>

          <IntelligenceCore
            fleetHealth={simResult ? simResult.simulated_health_index : 85}
            availabilityPct={100}
            activeWarnings={simRiskPct >= 35 && simRiskPct < 65 ? 1 : 0}
            criticalAssets={simRiskPct >= 65 ? 1 : 0}
            dataCoveragePct={100}
            compliancePct={95}
            size={190}
            label="SIMULATED HEALTH"
          />

          <div className="grid grid-cols-2 gap-3 text-xs pt-2 border-t" style={{ borderColor: "var(--border-subtle)" }}>
            <div>
              <div style={{ color: "var(--text-muted)" }}>Simulated Failure Risk</div>
              <div className="font-mono-tech text-lg font-bold" style={{ color: simRiskPct >= 50 ? "#EF4444" : "#10B981" }}>
                {simRiskPct.toFixed(1)}%
              </div>
            </div>
            <div>
              <div style={{ color: "var(--text-muted)" }}>Est. Breakdown Exposure</div>
              <div className="font-mono-tech text-lg font-bold">
                {simResult?.financial_estimate ? formatINR(simResult.financial_estimate.expected_breakdown_loss_inr) : "-"}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Sliders & OOD Warnings */}
      <div className="titan-panel rounded-xl p-5 space-y-4">
        <div className="text-xs font-orbitron tracking-widest" style={{ color: "var(--accent-secondary)" }}>
          OPERATING PARAMETER CONTROLS (LIVE MODEL RECALCULATION)
        </div>

        {simError && (
          <div className="p-3 rounded-lg border border-red-500/40 bg-red-500/10 text-red-400 text-xs">{simError}</div>
        )}

        {simResult?.ood_warnings?.length > 0 && (
          <div className="p-3 rounded-lg border border-amber-500/40 bg-amber-500/10 text-amber-300 text-xs space-y-1">
            <div className="font-semibold flex items-center gap-1.5">
              <AlertTriangle className="w-4 h-4" />
              <span>Out-of-Distribution Parameters Detected</span>
            </div>
            {simResult.ood_warnings.map((w: any, idx: number) => (
              <div key={idx}>• {w.message}</div>
            ))}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
          {[
            { key: "air_temperature", label: "Air Temperature [K]", min: 285, max: 320, step: 0.5 },
            { key: "process_temperature", label: "Process Temperature [K]", min: 295, max: 330, step: 0.5 },
            { key: "rotational_speed", label: "Rotational Speed [rpm]", min: 800, max: 3000, step: 10 },
            { key: "torque", label: "Torque [Nm]", min: 5, max: 90, step: 0.5 },
            { key: "tool_wear", label: "Tool Wear [min]", min: 0, max: 280, step: 1 },
          ].map((s) => (
            <div key={s.key} className="p-3 rounded-lg border" style={{ borderColor: "var(--border-subtle)" }}>
              <div className="flex justify-between mb-2">
                <span>{s.label}</span>
                <span className="font-mono-tech font-bold" style={{ color: "var(--accent-secondary)" }}>
                  {(simParams as any)[s.key]}
                </span>
              </div>
              <input
                type="range"
                min={s.min}
                max={s.max}
                step={s.step}
                value={(simParams as any)[s.key]}
                onChange={(e) => setSimParams({ ...simParams, [s.key]: Number(e.target.value) })}
                className="w-full"
              />
            </div>
          ))}

          <div className="p-3 rounded-lg border flex flex-col justify-between" style={{ borderColor: "var(--border-subtle)" }}>
            <div className="mb-2">Save This Scenario</div>
            <div className="flex gap-2">
              <input
                value={scenarioName}
                onChange={(e) => setScenarioName(e.target.value)}
                placeholder="Scenario name..."
                className="flex-1 px-2.5 py-1.5 rounded border text-xs outline-none"
                style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
              />
              <button
                onClick={handleSave}
                className="px-3 py-1.5 rounded text-xs font-semibold text-white flex items-center gap-1 cursor-pointer"
                style={{ backgroundColor: "var(--accent-primary)" }}
              >
                <Save className="w-3.5 h-3.5" />
                <span>Save</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Saved Scenarios Comparison */}
      {savedScenarios.length > 0 && (
        <div className="titan-panel rounded-xl p-5">
          <div className="text-xs font-orbitron tracking-widest mb-3" style={{ color: "var(--accent-secondary)" }}>
            SAVED SCENARIO COMPARISON
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {savedScenarios.map((sc) => (
              <div key={sc.id} className="p-3 rounded-lg border text-xs flex justify-between items-start" style={{ borderColor: "var(--border-subtle)" }}>
                <div>
                  <div className="font-semibold">{sc.name}</div>
                  <div className="font-mono-tech text-[11px] mt-1">
                    Baseline: {(sc.baseline_risk * 100).toFixed(1)}% → Sim: <strong>{(sc.simulated_risk * 100).toFixed(1)}%</strong>
                  </div>
                  <div className="text-[11px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                    Exposure: {formatINR(sc.financial_impact_inr)}
                  </div>
                </div>
                <button onClick={() => handleDeleteScenario(sc.id)} className="text-red-400 hover:opacity-80 cursor-pointer">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
