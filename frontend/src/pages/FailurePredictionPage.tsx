import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertOctagon, Play } from "lucide-react";
import api from "../services/api";
import { useAppStore } from "../stores/appStore";

export const FailurePredictionPage: React.FC = () => {
  const { alertThreshold, setAlertThreshold } = useAppStore();
  const [predictions, setPredictions] = useState<any[]>([]);
  const [form, setForm] = useState({
    machine_type: "H",
    air_temperature: 302.5,
    process_temperature: 311.0,
    rotational_speed: 1340,
    torque: 62.0,
    tool_wear: 218,
  });
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    api.get("/ml/predictions").then((r) => setPredictions(r.data)).catch(() => {});
  }, []);

  const runAdHoc = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res = await api.post("/ml/predict", { ...form, threshold: alertThreshold });
      setResult(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Prediction error");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold">AI Failure Prediction Engine</h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Real-time inference from trained scikit-learn pipelines with configurable alert threshold & leakage-free evaluation
          </p>
        </div>

        <div className="titan-panel rounded-lg px-4 py-2 flex items-center gap-3 text-xs">
          <span>Alert Threshold:</span>
          <input
            type="range"
            min="0.1"
            max="0.9"
            step="0.05"
            value={alertThreshold}
            onChange={(e) => setAlertThreshold(Number(e.target.value))}
          />
          <span className="font-mono-tech font-bold" style={{ color: "var(--accent-secondary)" }}>
            {(alertThreshold * 100).toFixed(0)}%
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Ad-hoc Predictor */}
        <form onSubmit={runAdHoc} className="lg:col-span-4 titan-panel rounded-xl p-5 space-y-3">
          <div className="flex items-center gap-2 text-xs font-orbitron tracking-widest" style={{ color: "var(--accent-secondary)" }}>
            <AlertOctagon className="w-4 h-4" />
            <span>LIVE MODEL INFERENCE</span>
          </div>

          {error && <div className="text-xs text-red-400 p-2 rounded bg-red-500/10 border border-red-500/30">{error}</div>}

          <div className="grid grid-cols-2 gap-2.5 text-xs">
            <div>
              <label className="block text-[10px] mb-1" style={{ color: "var(--text-muted)" }}>Machine Type</label>
              <select
                value={form.machine_type}
                onChange={(e) => setForm({ ...form, machine_type: e.target.value })}
                className="w-full px-2.5 py-1.5 rounded border outline-none"
                style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
              >
                <option value="L">L (Low Load)</option>
                <option value="M">M (Medium Load)</option>
                <option value="H">H (Heavy Duty)</option>
              </select>
            </div>
            {[
              { key: "air_temperature", label: "Air Temp [K]" },
              { key: "process_temperature", label: "Process Temp [K]" },
              { key: "rotational_speed", label: "Speed [rpm]" },
              { key: "torque", label: "Torque [Nm]" },
              { key: "tool_wear", label: "Tool Wear [min]" },
            ].map((f) => (
              <div key={f.key}>
                <label className="block text-[10px] mb-1" style={{ color: "var(--text-muted)" }}>{f.label}</label>
                <input
                  type="number"
                  step="0.1"
                  value={(form as any)[f.key]}
                  onChange={(e) => setForm({ ...form, [f.key]: Number(e.target.value) })}
                  className="w-full px-2.5 py-1.5 rounded border outline-none font-mono-tech"
                  style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
                />
              </div>
            ))}
          </div>

          <button
            type="submit"
            className="w-full py-2 rounded-lg text-xs font-semibold text-white flex items-center justify-center gap-1.5 cursor-pointer"
            style={{ backgroundColor: "var(--accent-primary)" }}
          >
            <Play className="w-3.5 h-3.5" />
            <span>Predict Failure Risk</span>
          </button>

          {result && (
            <div className="p-3 rounded-lg border text-xs space-y-1.5" style={{ borderColor: "var(--border-glow)", backgroundColor: "rgba(255,255,255,0.03)" }}>
              <div className="flex justify-between">
                <span>Failure Probability:</span>
                <span className="font-mono-tech font-bold text-base" style={{ color: result.predicted_failure ? "#EF4444" : "#10B981" }}>
                  {(result.failure_probability * 100).toFixed(1)}%
                </span>
              </div>
              <div>Classification: <strong>{result.predicted_failure ? "FAILURE ALERT" : "NOMINAL"}</strong></div>
              {result.probable_category && <div>Probable Mode: <strong>{result.probable_category}</strong></div>}
              <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>
                Model: {result.model_algorithm} v{result.model_version}
              </div>
            </div>
          )}
        </form>

        {/* Fleet Predictions Table */}
        <div className="lg:col-span-8 titan-panel rounded-xl p-5 overflow-x-auto">
          <div className="text-xs font-orbitron tracking-widest mb-3" style={{ color: "var(--accent-secondary)" }}>
            FLEET FAILURE PREDICTIONS
          </div>
          <table className="w-full text-xs text-left">
            <thead className="border-b text-[10px] uppercase" style={{ borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}>
              <tr>
                <th className="p-2.5">Machine</th>
                <th className="p-2.5">Risk Score</th>
                <th className="p-2.5">Alert @ {(alertThreshold * 100).toFixed(0)}%</th>
                <th className="p-2.5">Probable Mode</th>
                <th className="p-2.5">Top Model Factor</th>
              </tr>
            </thead>
            <tbody>
              {predictions.map((p) => {
                const isAlert = p.failure_probability >= alertThreshold;
                const topFactor = p.contributing_factors?.[0];
                return (
                  <tr
                    key={p.id}
                    onClick={() => navigate(`/machines/${p.machine_code}`)}
                    className="border-b last:border-0 hover:bg-white/5 cursor-pointer"
                    style={{ borderColor: "var(--border-subtle)" }}
                  >
                    <td className="p-2.5 font-mono-tech font-bold">{p.machine_code}</td>
                    <td className="p-2.5 font-mono-tech font-bold" style={{ color: isAlert ? "#EF4444" : "#10B981" }}>
                      {(p.failure_probability * 100).toFixed(1)}%
                    </td>
                    <td className="p-2.5">{isAlert ? "ALERT" : "OK"}</td>
                    <td className="p-2.5">{p.probable_category || "Nominal"}</td>
                    <td className="p-2.5 text-[11px]" style={{ color: "var(--text-muted)" }}>
                      {topFactor ? `${topFactor.feature} (${topFactor.contribution > 0 ? "+" : ""}${topFactor.contribution})` : "-"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
