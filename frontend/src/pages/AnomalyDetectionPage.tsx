import React, { useEffect, useState } from "react";
import { Radar, Check, UserCheck, ShieldCheck } from "lucide-react";
import api from "../services/api";

export const AnomalyDetectionPage: React.FC = () => {
  const [anomalies, setAnomalies] = useState<any[]>([]);
  const [statusFilter, setStatusFilter] = useState("All");
  const [scanMsg, setScanMsg] = useState("");

  const load = () => {
    api
      .get("/ops/anomalies", { params: statusFilter !== "All" ? { status: statusFilter } : {} })
      .then((r) => setAnomalies(r.data))
      .catch(() => {});
  };

  useEffect(() => {
    load();
  }, [statusFilter]);

  const handleScan = async () => {
    const res = await api.post("/ops/anomalies/scan");
    setScanMsg(`Scanned ${res.data.scanned_machines} machines • ${res.data.new_anomalies_detected} new anomalies detected.`);
    load();
  };

  const handleAction = async (id: number, action: string) => {
    await api.post(`/ops/anomalies/${id}/action`, {
      action,
      assigned_to: action === "assign" ? "Arjun Mehta" : undefined,
      feedback_accurate: action === "resolve" ? true : undefined,
    });
    load();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold">Anomaly Detection Engine</h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Isolation Forest, Rolling Z-Score & EWMA drift detection across machine telemetry
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="text-xs px-3 py-2 rounded-lg border outline-none"
            style={{ backgroundColor: "var(--bg-panel)", borderColor: "var(--border-subtle)" }}
          >
            {["All", "Open", "Acknowledged", "Assigned", "Resolved"].map((s) => (
              <option key={s} value={s}>Status: {s}</option>
            ))}
          </select>
          <button
            onClick={handleScan}
            className="flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold text-white cursor-pointer"
            style={{ backgroundColor: "var(--accent-primary)" }}
          >
            <Radar className="w-4 h-4" />
            <span>Run Fleet Anomaly Scan</span>
          </button>
        </div>
      </div>

      {scanMsg && (
        <div className="p-3 rounded-lg border text-xs border-emerald-500/40 bg-emerald-500/10 text-emerald-300">
          {scanMsg}
        </div>
      )}

      <div className="space-y-3">
        {anomalies.map((a) => (
          <div key={a.id} className="titan-panel rounded-xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="font-mono-tech text-xs font-bold" style={{ color: "var(--accent-secondary)" }}>
                  {a.machine_code}
                </span>
                <span
                  className={`text-[10px] px-2 py-0.5 rounded font-semibold ${
                    a.severity === "Critical"
                      ? "bg-red-500/20 text-red-400"
                      : a.severity === "High"
                      ? "bg-orange-500/20 text-orange-400"
                      : "bg-amber-500/20 text-amber-400"
                  }`}
                >
                  {a.severity}
                </span>
                <span className="text-xs font-semibold">{a.anomaly_type}</span>
                <span className="text-[11px] font-mono-tech px-2 py-0.5 rounded bg-white/5">{a.status}</span>
              </div>
              <div className="text-xs">
                Parameter: <strong>{a.affected_parameter}</strong> | Observed:{" "}
                <span className="font-mono-tech text-red-400">{a.observed_value}</span> | Expected:{" "}
                <span className="font-mono-tech">{a.expected_range}</span> | Deviation:{" "}
                <span className="font-mono-tech">{a.deviation_pct}%</span>
              </div>
              <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                Recommended: {a.recommended_action}
              </div>
            </div>

            {a.status !== "Resolved" && (
              <div className="flex items-center gap-2 shrink-0">
                {a.status === "Open" && (
                  <button
                    onClick={() => handleAction(a.id, "acknowledge")}
                    className="flex items-center gap-1 px-2.5 py-1.5 rounded border text-xs hover:bg-white/5 cursor-pointer"
                    style={{ borderColor: "var(--border-subtle)" }}
                  >
                    <Check className="w-3.5 h-3.5" />
                    <span>Acknowledge</span>
                  </button>
                )}
                <button
                  onClick={() => handleAction(a.id, "assign")}
                  className="flex items-center gap-1 px-2.5 py-1.5 rounded border text-xs hover:bg-white/5 cursor-pointer"
                  style={{ borderColor: "var(--border-subtle)" }}
                >
                  <UserCheck className="w-3.5 h-3.5" />
                  <span>Assign</span>
                </button>
                <button
                  onClick={() => handleAction(a.id, "resolve")}
                  className="flex items-center gap-1 px-2.5 py-1.5 rounded text-xs font-semibold bg-emerald-600 text-white cursor-pointer"
                >
                  <ShieldCheck className="w-3.5 h-3.5" />
                  <span>Resolve</span>
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
