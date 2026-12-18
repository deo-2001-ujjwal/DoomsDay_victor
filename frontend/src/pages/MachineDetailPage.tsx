import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import ReactECharts from "echarts-for-react";
import { ArrowLeft, Cpu, Download, Play, FlaskConical } from "lucide-react";
import api, { formatINR } from "../services/api";
import { useAppStore } from "../stores/appStore";
import { StatusBadge } from "../components/StatusBadge";
import { MachineSvg } from "../components/MachineSvg";

export const MachineDetailPage: React.FC = () => {
  const { machineCode } = useParams<{ machineCode: string }>();
  const navigate = useNavigate();
  const { theme, alertThreshold } = useAppStore();
  const [detail, setDetail] = useState<any>(null);
  const [scanning, setScanning] = useState(false);
  const [loading, setLoading] = useState(true);

  const fetchDetail = () => {
    setLoading(true);
    api
      .get(`/machines/${machineCode}`)
      .then((r) => setDetail(r.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchDetail();
  }, [machineCode]);

  const handleRunPrediction = async () => {
    setScanning(true);
    try {
      await api.post(`/machines/${machineCode}/predict`, null, { params: { threshold: alertThreshold } });
      await new Promise((res) => setTimeout(res, 700));
      fetchDetail();
    } finally {
      setScanning(false);
    }
  };

  if (loading || !detail) {
    return <div className="p-8 text-xs font-mono-tech">Loading asset telemetry...</div>;
  }

  const m = detail.machine;
  const readings = detail.readings || [];
  const latestR = readings[readings.length - 1] || {};
  const pred = detail.latest_prediction;

  const telemetryOption = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: "#9CA3AF", fontSize: 10 } },
    grid: { left: 45, right: 20, top: 32, bottom: 28 },
    xAxis: {
      type: "category",
      data: readings.map((r: any) => new Date(r.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })),
      axisLabel: { color: "#9CA3AF", fontSize: 10 },
    },
    yAxis: {
      type: "value",
      axisLabel: { color: "#9CA3AF", fontSize: 10 },
      splitLine: { lineStyle: { color: "rgba(255,255,255,0.06)" } },
    },
    series: [
      { name: "Torque (Nm)", type: "line", smooth: true, data: readings.map((r: any) => r.torque), itemStyle: { color: theme === "stark" ? "#FF304F" : "#39FF88" } },
      { name: "Tool Wear (min)", type: "line", smooth: true, data: readings.map((r: any) => r.tool_wear), itemStyle: { color: "#F59E0B" } },
      { name: "Process Temp (K)", type: "line", smooth: true, data: readings.map((r: any) => r.process_temperature), itemStyle: { color: "#51E5FF" } },
    ],
  };

  return (
    <div className="space-y-5 relative">
      {scanning && (
        <div
          className="fixed inset-0 z-40 pointer-events-none"
          style={{
            background:
              theme === "stark"
                ? "linear-gradient(180deg, transparent, rgba(225,6,44,0.18), rgba(81,229,255,0.25), transparent)"
                : "linear-gradient(180deg, transparent, rgba(0,200,120,0.18), rgba(57,255,136,0.25), transparent)",
          }}
        >
          <div className="w-full h-1 bg-current scan-sweep" />
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button onClick={() => navigate("/machines")} className="p-2 rounded-lg border hover:bg-white/5 cursor-pointer" style={{ borderColor: "var(--border-subtle)" }}>
            <ArrowLeft className="w-4 h-4" />
          </button>
          <MachineSvg category={m.category} size={48} />
          <div>
            <div className="flex items-center gap-2">
              <span className="font-mono-tech text-sm font-bold" style={{ color: "var(--accent-secondary)" }}>
                {m.machine_code}
              </span>
              <StatusBadge status={m.status} />
              {m.is_synthetic && (
                <span className="text-[10px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">
                  SYNTHETIC DEMO
                </span>
              )}
            </div>
            <h1 className="font-display text-xl font-bold">{m.name}</h1>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={handleRunPrediction}
            disabled={scanning}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold text-white cursor-pointer"
            style={{ backgroundColor: "var(--accent-primary)" }}
          >
            <Play className="w-3.5 h-3.5" />
            <span>{scanning ? "SCANNING..." : "Run ML Prediction"}</span>
          </button>
          <button
            onClick={() => navigate(`/what-if?machine=${m.machine_code}`)}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs font-semibold hover:bg-white/5 cursor-pointer"
            style={{ borderColor: "var(--border-subtle)" }}
          >
            <FlaskConical className="w-3.5 h-3.5" />
            <span>Open in What-If Lab</span>
          </button>
          <a
            href={`/api/knowledge/reports/download?report_type=machine_health&format=pdf&machine_code=${m.machine_code}`}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs font-semibold hover:bg-white/5"
            style={{ borderColor: "var(--border-subtle)" }}
          >
            <Download className="w-3.5 h-3.5" />
            <span>PDF Report</span>
          </a>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {[
          { label: "Health Score", value: `${m.health_score.toFixed(1)}%` },
          { label: "Failure Probability", value: `${(m.failure_risk * 100).toFixed(1)}%` },
          { label: "Torque", value: `${latestR.torque ?? "-"} Nm` },
          { label: "Tool Wear", value: `${latestR.tool_wear ?? "-"} min` },
          { label: "Est. Breakdown Exposure", value: detail.financial_impact ? formatINR(detail.financial_impact.expected_breakdown_loss_inr) : "-" },
        ].map((item) => (
          <div key={item.label} className="titan-panel rounded-xl p-3.5">
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>{item.label}</div>
            <div className="font-mono-tech text-lg font-bold mt-1">{item.value}</div>
          </div>
        ))}
      </div>

      {/* Telemetry Chart & XAI Contributing Factors */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7 titan-panel rounded-xl p-5">
          <div className="text-xs font-orbitron tracking-widest mb-2" style={{ color: "var(--accent-secondary)" }}>
            HISTORICAL OPERATING PARAMETERS
          </div>
          <ReactECharts option={telemetryOption} style={{ height: 280 }} />
        </div>

        <div className="lg:col-span-5 titan-panel rounded-xl p-5">
          <div className="text-xs font-orbitron tracking-widest mb-1" style={{ color: "var(--accent-secondary)" }}>
            MODEL EXPLANATION (LOCAL ATTRIBUTION)
          </div>
          <p className="text-[11px] mb-3" style={{ color: "var(--text-muted)" }}>
            Probable Category: <strong>{pred?.probable_category || "Normal Operating Envelope"}</strong>. Model explanations do not confirm physical root cause.
          </p>
          <div className="space-y-2">
            {(pred?.contributing_factors || []).map((cf: any) => (
              <div key={cf.feature} className="p-2 rounded border text-xs" style={{ borderColor: "var(--border-subtle)" }}>
                <div className="flex justify-between">
                  <span className="font-medium">{cf.feature}</span>
                  <span className={`font-mono-tech font-bold ${cf.contribution > 0 ? "text-red-400" : "text-emerald-400"}`}>
                    {cf.contribution > 0 ? `+${cf.contribution.toFixed(3)}` : cf.contribution.toFixed(3)}
                  </span>
                </div>
                <div className="text-[10px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                  Observed: {cf.observed_value} • Training Baseline: {cf.baseline_value}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Similar Historical Incidents & Maintenance History */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="titan-panel rounded-xl p-5">
          <div className="text-xs font-orbitron tracking-widest mb-3" style={{ color: "var(--accent-secondary)" }}>
            SIMILAR HISTORICAL INCIDENTS (COSINE SIMILARITY)
          </div>
          <div className="space-y-2.5">
            {(detail.similar_incidents || []).map((inc: any) => (
              <div key={inc.incident_id} className="p-3 rounded-lg border text-xs" style={{ borderColor: "var(--border-subtle)" }}>
                <div className="flex justify-between font-semibold">
                  <span>{inc.machine_code} — {inc.failure_category}</span>
                  <span className="font-mono-tech" style={{ color: "var(--accent-secondary)" }}>{inc.similarity_score}% Match</span>
                </div>
                <div className="text-[11px] mt-1" style={{ color: "var(--text-muted)" }}>
                  Action: {inc.maintenance_action}
                </div>
                <div className="text-[10px] mt-1 font-mono-tech">
                  Downtime: {inc.downtime_hours}h • Cost: {formatINR(inc.repair_cost_inr)} • Outcome: {inc.outcome}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="titan-panel rounded-xl p-5">
          <div className="text-xs font-orbitron tracking-widest mb-3" style={{ color: "var(--accent-secondary)" }}>
            MAINTENANCE HISTORY & ANOMALIES
          </div>
          <div className="space-y-2">
            {(detail.anomalies || []).map((a: any) => (
              <div key={a.id} className="p-2.5 rounded-lg border text-xs" style={{ borderColor: "var(--border-subtle)" }}>
                <div className="flex justify-between font-semibold">
                  <span>{a.affected_parameter} ({a.severity})</span>
                  <span>{a.status}</span>
                </div>
                <div className="text-[11px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                  {a.recommended_action}
                </div>
              </div>
            ))}
            {(detail.maintenance_history || []).map((mh: any) => (
              <div key={mh.id} className="p-2.5 rounded-lg border text-xs" style={{ borderColor: "var(--border-subtle)" }}>
                <div className="flex justify-between font-semibold">
                  <span>{mh.maintenance_type} — {mh.failure_category}</span>
                  <span className="font-mono-tech">{formatINR(mh.cost_inr)}</span>
                </div>
                <div className="text-[11px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                  {mh.action_taken} ({mh.technician_name})
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
