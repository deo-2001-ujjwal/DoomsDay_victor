import React, { useEffect, useState } from "react";
import ReactECharts from "echarts-for-react";
import { BrainCircuit } from "lucide-react";
import api from "../services/api";

export const ExplainableAIPage: React.FC = () => {
  const [machines, setMachines] = useState<any[]>([]);
  const [selectedCode, setSelectedCode] = useState("M-102");
  const [xai, setXai] = useState<any>(null);

  useEffect(() => {
    api.get("/machines").then((r) => setMachines(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedCode) return;
    api.get(`/ml/xai/${selectedCode}`).then((r) => setXai(r.data)).catch(() => {});
  }, [selectedCode]);

  const localOption = xai
    ? {
        backgroundColor: "transparent",
        tooltip: { trigger: "axis" },
        grid: { left: 150, right: 24, top: 16, bottom: 24 },
        xAxis: { type: "value", axisLabel: { color: "#9CA3AF", fontSize: 10 }, splitLine: { lineStyle: { color: "rgba(255,255,255,0.06)" } } },
        yAxis: {
          type: "category",
          data: xai.local_contributions.map((c: any) => c.feature),
          axisLabel: { color: "#D1D5DB", fontSize: 10 },
        },
        series: [
          {
            type: "bar",
            data: xai.local_contributions.map((c: any) => ({
              value: c.contribution,
              itemStyle: { color: c.contribution > 0 ? "#EF4444" : "#10B981" },
            })),
          },
        ],
      }
    : {};

  const globalOption = xai
    ? {
        backgroundColor: "transparent",
        tooltip: { trigger: "axis" },
        grid: { left: 150, right: 24, top: 16, bottom: 24 },
        xAxis: { type: "value", axisLabel: { color: "#9CA3AF", fontSize: 10 }, splitLine: { lineStyle: { color: "rgba(255,255,255,0.06)" } } },
        yAxis: {
          type: "category",
          data: xai.global_importance.map((g: any) => g.feature),
          axisLabel: { color: "#D1D5DB", fontSize: 10 },
        },
        series: [
          {
            type: "bar",
            data: xai.global_importance.map((g: any) => g.importance),
            itemStyle: { color: "#51E5FF" },
          },
        ],
      }
    : {};

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <BrainCircuit className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
            <span>Explainable AI (XAI)</span>
          </h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Dynamic local prediction attributions and global model feature importance. Explanations reflect model behavior, not confirmed physical root causes.
          </p>
        </div>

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
      </div>

      {xai && (
        <>
          <div className="titan-panel rounded-xl p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div>
              Asset: <strong className="font-mono-tech">{xai.machine_code}</strong> ({xai.machine_name}) • Model:{" "}
              <strong className="font-mono-tech">{xai.model_name}</strong>
            </div>
            <div>
              Predicted Failure Risk:{" "}
              <strong className="font-mono-tech text-sm" style={{ color: xai.failure_probability >= 0.5 ? "#EF4444" : "#10B981" }}>
                {(xai.failure_probability * 100).toFixed(1)}%
              </strong>
              {xai.probable_category && <span className="ml-2">({xai.probable_category})</span>}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="titan-panel rounded-xl p-5">
              <div className="text-xs font-orbitron tracking-widest mb-2" style={{ color: "var(--accent-secondary)" }}>
                LOCAL FEATURE ATTRIBUTION (PROBABILITY DELTA)
              </div>
              <ReactECharts option={localOption} style={{ height: 280 }} />
            </div>

            <div className="titan-panel rounded-xl p-5">
              <div className="text-xs font-orbitron tracking-widest mb-2" style={{ color: "var(--accent-secondary)" }}>
                GLOBAL MODEL FEATURE IMPORTANCE
              </div>
              <ReactECharts option={globalOption} style={{ height: 280 }} />
            </div>
          </div>
        </>
      )}
    </div>
  );
};
