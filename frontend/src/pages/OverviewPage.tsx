import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import ReactECharts from "echarts-for-react";
import {
  Cpu,
  CheckCircle2,
  AlertTriangle,
  XOctagon,
  Radar,
  IndianRupee,
  ArrowUpRight,
  Clock,
} from "lucide-react";
import api, { formatINR } from "../services/api";
import { useAppStore } from "../stores/appStore";
import { IntelligenceCore } from "../components/IntelligenceCore";
import { StatusBadge } from "../components/StatusBadge";

export const OverviewPage: React.FC = () => {
  const { selectedFacilityId, theme } = useAppStore();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    setLoading(true);
    api
      .get("/dashboard/overview", { params: selectedFacilityId ? { facility_id: selectedFacilityId } : {} })
      .then((r) => setData(r.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [selectedFacilityId]);

  if (loading || !data) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-10 w-80 rounded bg-white/5" />
        <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-24 rounded-xl bg-white/5" />
          ))}
        </div>
        <div className="h-72 rounded-xl bg-white/5" />
      </div>
    );
  }

  const accent = theme === "stark" ? "#FF304F" : "#39FF88";
  const secondary = theme === "stark" ? "#51E5FF" : "#9AFFCE";

  const kpis = [
    { label: "Total Machines", value: data.kpis.total_machines, icon: Cpu, color: "var(--accent-secondary)", onClick: () => navigate("/machines") },
    { label: "Healthy Machines", value: data.kpis.healthy_machines, icon: CheckCircle2, color: "#10B981", onClick: () => navigate("/machines?status=Healthy") },
    { label: "Machines at Risk", value: data.kpis.machines_at_risk, icon: AlertTriangle, color: "#F59E0B", onClick: () => navigate("/machines?status=Warning") },
    { label: "Critical Machines", value: data.kpis.critical_machines, icon: XOctagon, color: "#EF4444", onClick: () => navigate("/machines?status=Critical") },
    { label: "Active Anomalies", value: data.kpis.active_anomalies, icon: Radar, color: "#F59E0B", onClick: () => navigate("/anomalies") },
    { label: "Est. Financial Exposure", value: formatINR(data.kpis.estimated_financial_exposure_inr), icon: IndianRupee, color: "var(--accent-metal)", onClick: () => navigate("/financial") },
  ];

  const trendOption = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    grid: { left: 40, right: 16, top: 20, bottom: 28 },
    xAxis: {
      type: "category",
      data: data.health_trend.map((d: any) => d.date),
      axisLabel: { color: "#9CA3AF", fontSize: 10 },
      axisLine: { lineStyle: { color: "rgba(255,255,255,0.12)" } },
    },
    yAxis: {
      type: "value",
      min: 50,
      max: 100,
      axisLabel: { color: "#9CA3AF", fontSize: 10 },
      splitLine: { lineStyle: { color: "rgba(255,255,255,0.06)" } },
    },
    series: [
      {
        name: "Avg Fleet Health %",
        type: "line",
        smooth: true,
        data: data.health_trend.map((d: any) => d.avg_health),
        lineStyle: { color: secondary, width: 2.5 },
        itemStyle: { color: accent },
        areaStyle: { color: theme === "stark" ? "rgba(81,229,255,0.12)" : "rgba(57,255,136,0.12)" },
      },
    ],
  };

  const riskPieOption = {
    backgroundColor: "transparent",
    tooltip: { trigger: "item" },
    legend: { bottom: 0, textStyle: { color: "#9CA3AF", fontSize: 10 } },
    series: [
      {
        type: "pie",
        radius: ["45%", "72%"],
        center: ["50%", "44%"],
        label: { show: false },
        data: data.risk_distribution,
        color: ["#10B981", "#F59E0B", "#FB923C", "#EF4444"],
      },
    ],
  };

  return (
    <div className="space-y-6">
      {/* Header + Compact System Status */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight">
            Industrial Intelligence Command Center
          </h1>
          <p className="text-xs mt-0.5" style={{ color: "var(--text-muted)" }}>
            Real-time predictive diagnostics, anomaly telemetry, and operational risk intelligence
          </p>
        </div>

        <div
          className="flex flex-wrap items-center gap-3 px-3 py-2 rounded-lg border text-[11px] font-mono-tech"
          style={{ backgroundColor: "var(--bg-panel)", borderColor: "var(--border-subtle)" }}
        >
          <span className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-emerald-400" />
            ENGINE: {data.system_status.analytics_engine}
          </span>
          <span className="opacity-40">|</span>
          <span>MODEL: {data.system_status.model_name}</span>
          <span className="opacity-40">|</span>
          <span>ASSETS: {data.system_status.monitored_machines}</span>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {kpis.map((k) => {
          const Icon = k.icon;
          return (
            <button
              key={k.label}
              onClick={k.onClick}
              className="titan-panel rounded-xl p-4 text-left cursor-pointer group"
            >
              <div className="flex items-center justify-between">
                <Icon className="w-4 h-4" style={{ color: k.color }} />
                <ArrowUpRight className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 transition-opacity" style={{ color: "var(--accent-secondary)" }} />
              </div>
              <div className="font-mono-tech text-xl font-bold mt-2">{k.value}</div>
              <div className="text-[11px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                {k.label}
              </div>
            </button>
          );
        })}
      </div>

      {/* Central Core + Health Trend + Risk Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-5 titan-panel rounded-xl p-5 flex flex-col justify-center">
          <div className="text-xs font-orbitron tracking-widest mb-3" style={{ color: "var(--accent-secondary)" }}>
            TITAN INTELLIGENCE CORE
          </div>
          <IntelligenceCore
            fleetHealth={data.core.fleet_health}
            availabilityPct={data.core.availability_pct}
            activeWarnings={data.core.active_warnings}
            criticalAssets={data.core.critical_assets}
            dataCoveragePct={data.core.data_coverage_pct}
            compliancePct={data.core.maintenance_compliance_pct}
          />
        </div>

        <div className="lg:col-span-4 titan-panel rounded-xl p-5 flex flex-col">
          <div className="text-xs font-orbitron tracking-widest mb-2" style={{ color: "var(--accent-secondary)" }}>
            FLEET HEALTH TREND (7D)
          </div>
          <div className="flex-1 min-h-[240px]">
            <ReactECharts option={trendOption} style={{ height: "100%", minHeight: 240 }} />
          </div>
        </div>

        <div className="lg:col-span-3 titan-panel rounded-xl p-5 flex flex-col">
          <div className="text-xs font-orbitron tracking-widest mb-2" style={{ color: "var(--accent-secondary)" }}>
            FAILURE RISK DISTRIBUTION
          </div>
          <div className="flex-1 min-h-[240px]">
            <ReactECharts option={riskPieOption} style={{ height: "100%", minHeight: 240 }} />
          </div>
        </div>
      </div>

      {/* Top 5 High-Risk Machines & Fleet Health Heatmap */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-6 titan-panel rounded-xl p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-orbitron tracking-widest" style={{ color: "var(--accent-secondary)" }}>
              TOP 5 HIGH-RISK MACHINES
            </h2>
            <button onClick={() => navigate("/predictions")} className="text-xs hover:underline cursor-pointer" style={{ color: "var(--accent-secondary)" }}>
              View All
            </button>
          </div>
          <div className="space-y-2">
            {data.top_risk_machines.map((m: any) => (
              <div
                key={m.machine_code}
                onClick={() => navigate(`/machines/${m.machine_code}`)}
                className="flex items-center justify-between p-2.5 rounded-lg border hover:bg-white/5 cursor-pointer"
                style={{ borderColor: "var(--border-subtle)" }}
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono-tech text-xs font-bold">{m.machine_code}</span>
                    <span className="text-xs font-medium">{m.name}</span>
                  </div>
                  <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                    {m.category} • Exposure: {formatINR(m.financial_exposure_inr)}
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <div className="font-mono-tech text-xs font-bold text-red-400">
                      {(m.failure_risk * 100).toFixed(1)}%
                    </div>
                    <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>
                      Risk
                    </div>
                  </div>
                  <StatusBadge status={m.status} />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-6 titan-panel rounded-xl p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-orbitron tracking-widest" style={{ color: "var(--accent-secondary)" }}>
              MACHINE HEALTH HEATMAP
            </h2>
            <span className="text-[11px]" style={{ color: "var(--text-muted)" }}>
              Click asset to inspect
            </span>
          </div>
          <div className="grid grid-cols-4 sm:grid-cols-6 gap-2">
            {data.heatmap.map((m: any) => {
              const bg =
                m.status === "Critical"
                  ? "rgba(239,68,68,0.22)"
                  : m.status === "Warning"
                  ? "rgba(245,158,11,0.22)"
                  : m.status === "Offline"
                  ? "rgba(107,114,128,0.22)"
                  : m.status === "Under Maintenance"
                  ? "rgba(59,130,246,0.22)"
                  : "rgba(16,185,129,0.18)";
              const border =
                m.status === "Critical"
                  ? "#EF4444"
                  : m.status === "Warning"
                  ? "#F59E0B"
                  : m.status === "Offline"
                  ? "#6B7280"
                  : m.status === "Under Maintenance"
                  ? "#3B82F6"
                  : "#10B981";
              return (
                <button
                  key={m.machine_code}
                  onClick={() => navigate(`/machines/${m.machine_code}`)}
                  className="p-2 rounded-lg border text-left transition-transform hover:scale-[1.03] cursor-pointer"
                  style={{ backgroundColor: bg, borderColor: border }}
                  title={`${m.name} (${m.status})`}
                >
                  <div className="font-mono-tech text-[11px] font-bold">{m.machine_code}</div>
                  <div className="font-mono-tech text-xs mt-0.5">{m.health_score.toFixed(0)}%</div>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Bottom Row: Anomalies + Upcoming Maintenance + Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="titan-panel rounded-xl p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-orbitron tracking-widest" style={{ color: "var(--accent-secondary)" }}>
              RECENT ANOMALIES
            </h2>
            <button onClick={() => navigate("/anomalies")} className="text-xs hover:underline cursor-pointer" style={{ color: "var(--accent-secondary)" }}>
              Manage
            </button>
          </div>
          <div className="space-y-2">
            {data.recent_anomalies.map((a: any) => (
              <div
                key={a.id}
                onClick={() => navigate("/anomalies")}
                className="p-2.5 rounded-lg border text-xs cursor-pointer hover:bg-white/5"
                style={{ borderColor: "var(--border-subtle)" }}
              >
                <div className="flex justify-between">
                  <span className="font-semibold">{a.affected_parameter}</span>
                  <span className={a.severity === "Critical" ? "text-red-400 font-bold" : "text-amber-400"}>
                    {a.severity}
                  </span>
                </div>
                <div className="text-[11px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                  Observed: {a.observed_value} (Dev {a.deviation_pct}%) • {a.status}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="titan-panel rounded-xl p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-orbitron tracking-widest" style={{ color: "var(--accent-secondary)" }}>
              UPCOMING MAINTENANCE
            </h2>
            <button onClick={() => navigate("/work-orders")} className="text-xs hover:underline cursor-pointer" style={{ color: "var(--accent-secondary)" }}>
              Work Orders
            </button>
          </div>
          <div className="space-y-2">
            {data.upcoming_maintenance.map((w: any) => (
              <div
                key={w.id}
                onClick={() => navigate("/work-orders")}
                className="p-2.5 rounded-lg border text-xs cursor-pointer hover:bg-white/5"
                style={{ borderColor: "var(--border-subtle)" }}
              >
                <div className="flex justify-between">
                  <span className="font-mono-tech font-semibold">{w.order_code}</span>
                  <span className="text-[11px]" style={{ color: "var(--accent-secondary)" }}>{w.status}</span>
                </div>
                <div className="mt-0.5 truncate">{w.title}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="titan-panel rounded-xl p-5">
          <h2 className="text-xs font-orbitron tracking-widest mb-3" style={{ color: "var(--accent-secondary)" }}>
            RECENT SYSTEM ACTIVITY
          </h2>
          <div className="space-y-2">
            {data.recent_activity.map((act: any, idx: number) => (
              <div key={idx} className="flex items-start gap-2 text-xs py-1.5 border-b last:border-0" style={{ borderColor: "var(--border-subtle)" }}>
                <Clock className="w-3.5 h-3.5 mt-0.5 shrink-0" style={{ color: "var(--accent-secondary)" }} />
                <div>
                  <div className="font-mono-tech text-[11px]">{act.action}</div>
                  <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>
                    {act.resource || "System"} • {new Date(act.created_at).toLocaleTimeString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
