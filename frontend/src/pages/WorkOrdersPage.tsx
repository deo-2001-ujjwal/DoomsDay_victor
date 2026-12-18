import React, { useEffect, useState } from "react";
import { ClipboardList, CheckCircle2, Users } from "lucide-react";
import api, { formatINR } from "../services/api";
import { useAppStore } from "../stores/appStore";

export const WorkOrdersPage: React.FC = () => {
  const user = useAppStore((s) => s.user);
  const [orders, setOrders] = useState<any[]>([]);
  const [techs, setTechs] = useState<any[]>([]);

  const load = () => {
    api.get("/ops/work-orders").then((r) => setOrders(r.data)).catch(() => {});
    api.get("/ops/technicians").then((r) => setTechs(r.data)).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const updateStatus = async (id: number, status: string) => {
    await api.post(`/ops/work-orders/${id}/status`, { status, approved_by: user?.full_name || "Engineer" });
    load();
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-2xl font-bold flex items-center gap-2">
          <ClipboardList className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
          <span>Work Orders & Human Approval</span>
        </h1>
        <p className="text-xs" style={{ color: "var(--text-muted)" }}>
          All AI-recommended maintenance actions require explicit human authorization before execution.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8 space-y-3">
          {orders.map((w) => (
            <div key={w.id} className="titan-panel rounded-xl p-4 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono-tech text-xs font-bold" style={{ color: "var(--accent-secondary)" }}>{w.order_code}</span>
                  <span className="font-semibold text-sm">{w.title}</span>
                </div>
                <span className="text-xs font-mono-tech px-2 py-0.5 rounded bg-white/10">{w.status}</span>
              </div>
              <p className="text-xs" style={{ color: "var(--text-muted)" }}>{w.description}</p>
              <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t text-xs" style={{ borderColor: "var(--border-subtle)" }}>
                <div className="font-mono-tech text-[11px]">
                  Tech: {w.technician_name} • Est: {w.estimated_hours}h • Cost: {formatINR(w.estimated_cost_inr)}
                </div>
                <div className="flex items-center gap-2">
                  {!w.human_approved && (
                    <button
                      onClick={() => updateStatus(w.id, "Approved")}
                      className="flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-600 text-white text-xs font-semibold cursor-pointer"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span>Approve</span>
                    </button>
                  )}
                  {w.status !== "Completed" && (
                    <button
                      onClick={() => updateStatus(w.id, "Completed")}
                      className="px-2.5 py-1 rounded border text-xs hover:bg-white/5 cursor-pointer"
                      style={{ borderColor: "var(--border-subtle)" }}
                    >
                      Mark Completed
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="lg:col-span-4 titan-panel rounded-xl p-5 space-y-3 h-fit">
          <div className="flex items-center gap-2 text-xs font-orbitron tracking-widest" style={{ color: "var(--accent-secondary)" }}>
            <Users className="w-4 h-4" />
            <span>TECHNICIAN ROSTER</span>
          </div>
          {techs.map((t) => (
            <div key={t.id} className="p-2.5 rounded-lg border text-xs" style={{ borderColor: "var(--border-subtle)" }}>
              <div className="flex justify-between font-semibold">
                <span>{t.name}</span>
                <span className={t.availability === "Available" ? "text-emerald-400" : "text-amber-400"}>{t.availability}</span>
              </div>
              <div className="text-[11px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                {t.specialty} • {t.shift} Shift • {formatINR(t.hourly_rate_inr)}/hr
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
