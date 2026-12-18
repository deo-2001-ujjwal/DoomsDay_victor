import React, { useEffect, useState } from "react";
import ReactECharts from "echarts-for-react";
import { IndianRupee, Calculator } from "lucide-react";
import api, { formatINR } from "../services/api";

export const FinancialIntelligencePage: React.FC = () => {
  const [overview, setOverview] = useState<any>(null);
  const [calcForm, setCalcForm] = useState({
    failure_probability: 0.65,
    production_loss_per_hour: 45000,
    expected_downtime_hours: 8,
    emergency_repair_cost: 120000,
    planned_maintenance_cost: 28000,
    spare_part_cost: 18000,
    labour_cost: 10000,
    post_maintenance_risk: 0.05,
  });
  const [calcRes, setCalcRes] = useState<any>(null);

  useEffect(() => {
    api.get("/ops/financial/overview").then((r) => {
      setOverview(r.data);
      if (r.data.settings) {
        setCalcForm((prev) => ({ ...prev, ...r.data.settings }));
      }
    });
  }, []);

  useEffect(() => {
    api.post("/ops/financial/calculate", calcForm).then((r) => setCalcRes(r.data)).catch(() => {});
  }, [calcForm]);

  const topMachines = overview?.machines?.slice(0, 8) || [];
  const barOption = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    grid: { left: 70, right: 20, top: 20, bottom: 28 },
    xAxis: { type: "category", data: topMachines.map((m: any) => m.machine_code), axisLabel: { color: "#9CA3AF", fontSize: 10 } },
    yAxis: { type: "value", axisLabel: { color: "#9CA3AF", fontSize: 10 }, splitLine: { lineStyle: { color: "rgba(255,255,255,0.06)" } } },
    series: [
      {
        name: "Expected Breakdown Loss (INR)",
        type: "bar",
        data: topMachines.map((m: any) => m.expected_breakdown_loss_inr),
        itemStyle: { color: "#EF4444" },
      },
      {
        name: "Planned Maint. Cost (INR)",
        type: "bar",
        data: topMachines.map((m: any) => m.total_planned_maintenance_cost_inr),
        itemStyle: { color: "#10B981" },
      },
    ],
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-2xl font-bold flex items-center gap-2">
          <IndianRupee className="w-6 h-6" style={{ color: "var(--accent-metal)" }} />
          <span>Financial Risk & Maintenance Intelligence</span>
        </h1>
        <p className="text-xs" style={{ color: "var(--text-muted)" }}>
          All calculations use explicit single-cycle maintenance horizons in INR. Scenario overrides are labelled separately from model-derived risks.
        </p>
      </div>

      {overview && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          {[
            { label: "Total Financial Exposure", value: formatINR(overview.summary.total_financial_exposure_inr), color: "#EF4444" },
            { label: "Est. Planned Maint. Spend", value: formatINR(overview.summary.estimated_maintenance_expenditure_inr), color: "var(--accent-secondary)" },
            { label: "Potential Net Savings", value: formatINR(overview.summary.potential_net_savings_inr), color: "#10B981" },
            { label: "Cost of Delayed Maint.", value: formatINR(overview.summary.cost_of_delayed_maintenance_inr), color: "#F59E0B" },
            { label: "Annual Budget Utilized", value: `${overview.summary.budget_utilization_pct}%`, color: "var(--accent-metal)" },
          ].map((k) => (
            <div key={k.label} className="titan-panel rounded-xl p-4">
              <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>{k.label}</div>
              <div className="font-mono-tech text-lg font-bold mt-1" style={{ color: k.color }}>{k.value}</div>
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Interactive Calculator */}
        <div className="lg:col-span-5 titan-panel rounded-xl p-5 space-y-3">
          <div className="flex items-center gap-2 text-xs font-orbitron tracking-widest" style={{ color: "var(--accent-secondary)" }}>
            <Calculator className="w-4 h-4" />
            <span>SCENARIO FINANCIAL CALCULATOR (INR)</span>
          </div>
          <div className="grid grid-cols-2 gap-2.5 text-xs">
            {[
              { key: "failure_probability", label: "Baseline Failure Prob (0-1)", step: 0.05 },
              { key: "post_maintenance_risk", label: "Post-Maint. Prob (0-1)", step: 0.01 },
              { key: "production_loss_per_hour", label: "Prod. Loss / Hr (INR)", step: 1000 },
              { key: "expected_downtime_hours", label: "Expected Downtime (hrs)", step: 0.5 },
              { key: "emergency_repair_cost", label: "Emergency Repair (INR)", step: 5000 },
              { key: "planned_maintenance_cost", label: "Planned Maint. (INR)", step: 1000 },
              { key: "spare_part_cost", label: "Spare Parts (INR)", step: 1000 },
              { key: "labour_cost", label: "Labour Cost (INR)", step: 1000 },
            ].map((f) => (
              <div key={f.key}>
                <label className="block text-[10px] mb-1" style={{ color: "var(--text-muted)" }}>{f.label}</label>
                <input
                  type="number"
                  step={f.step}
                  value={(calcForm as any)[f.key]}
                  onChange={(e) => setCalcForm({ ...calcForm, [f.key]: Number(e.target.value) })}
                  className="w-full px-2.5 py-1.5 rounded border font-mono-tech outline-none"
                  style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
                />
              </div>
            ))}
          </div>

          {calcRes && (
            <div className="p-3 rounded-lg border text-xs space-y-1.5" style={{ borderColor: "var(--border-glow)", backgroundColor: "rgba(255,255,255,0.03)" }}>
              <div className="flex justify-between"><span>Breakdown Cost:</span><strong className="font-mono-tech">{formatINR(calcRes.breakdown_cost_inr)}</strong></div>
              <div className="flex justify-between"><span>Expected Breakdown Loss:</span><strong className="font-mono-tech text-red-400">{formatINR(calcRes.expected_breakdown_loss_inr)}</strong></div>
              <div className="flex justify-between"><span>Expected Net Savings:</span><strong className="font-mono-tech text-emerald-400">{formatINR(calcRes.expected_net_savings_inr)}</strong></div>
              <div className="flex justify-between text-[11px]" style={{ color: "var(--text-muted)" }}>
                <span>Best / Worst Case Loss:</span>
                <span className="font-mono-tech">{formatINR(calcRes.best_case_loss_inr)} / {formatINR(calcRes.worst_case_loss_inr)}</span>
              </div>
            </div>
          )}
        </div>

        <div className="lg:col-span-7 titan-panel rounded-xl p-5">
          <div className="text-xs font-orbitron tracking-widest mb-2" style={{ color: "var(--accent-secondary)" }}>
            MACHINE-WISE FINANCIAL RISK RANKING
          </div>
          <ReactECharts option={barOption} style={{ height: 320 }} />
        </div>
      </div>
    </div>
  );
};
