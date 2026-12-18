import React, { useEffect, useState } from "react";
import { CalendarClock, PlusCircle, ShieldAlert } from "lucide-react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import { StatusBadge } from "../components/StatusBadge";

export const MaintenancePlannerPage: React.FC = () => {
  const [queue, setQueue] = useState<any[]>([]);
  const [createdMsg, setCreatedMsg] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    api.get("/ops/maintenance/priority-queue").then((r) => setQueue(r.data)).catch(() => {});
  }, []);

  const handleGenerateWO = async (item: any) => {
    const res = await api.post("/ops/work-orders", {
      machine_id: item.machine_id,
      technician_id: item.suggested_technician?.id || null,
      title: `Planned ${item.urgency} Maintenance — ${item.machine_code}`,
      description: `Scheduled via TITAN Priority Engine (Score ${item.priority_score}/100). ${item.safety_compliance_note}`,
      priority: item.urgency,
      scheduled_date: item.recommended_date,
      estimated_hours: 4.0,
      estimated_cost_inr: 28000.0,
      spare_parts_required: "Standard Inspection & Wear Kit",
    });
    setCreatedMsg(`Work Order ${res.data.order_code} created (Pending Human Approval).`);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <CalendarClock className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
            <span>Intelligent Maintenance Planner</span>
          </h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Ranked by failure risk, criticality, and downstream dependencies. All recommendations require human engineering approval.
          </p>
        </div>
        <button
          onClick={() => navigate("/work-orders")}
          className="px-4 py-2 rounded-lg border text-xs font-semibold hover:bg-white/5 cursor-pointer"
          style={{ borderColor: "var(--border-subtle)" }}
        >
          View Work Orders
        </button>
      </div>

      {createdMsg && (
        <div className="p-3 rounded-lg border text-xs border-emerald-500/40 bg-emerald-500/10 text-emerald-300">
          {createdMsg}
        </div>
      )}

      <div className="space-y-2.5">
        {queue.slice(0, 12).map((item, idx) => (
          <div key={item.machine_code} className="titan-panel rounded-xl p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono-tech text-xs px-2 py-0.5 rounded bg-white/10">#{idx + 1}</span>
                <span className="font-mono-tech text-sm font-bold" style={{ color: "var(--accent-secondary)" }}>
                  {item.machine_code}
                </span>
                <span className="text-sm font-semibold">{item.machine_name}</span>
                <StatusBadge status={item.status} />
                <span className="text-xs font-mono-tech font-bold">Priority: {item.priority_score}/100</span>
              </div>
              <div className="text-xs" style={{ color: "var(--text-muted)" }}>
                Risk: {(item.failure_risk * 100).toFixed(1)}% • Criticality: {item.criticality} • Downstream Links:{" "}
                {item.downstream_dependencies} • Suggested Tech: <strong>{item.suggested_technician?.name || "Unassigned"}</strong>
              </div>
              <div className="text-[11px] flex items-center gap-1 text-amber-300">
                <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
                <span>{item.safety_compliance_note}</span>
              </div>
            </div>

            <button
              onClick={() => handleGenerateWO(item)}
              className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold text-white shrink-0 cursor-pointer"
              style={{ backgroundColor: "var(--accent-primary)" }}
            >
              <PlusCircle className="w-4 h-4" />
              <span>Generate Work Order</span>
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
