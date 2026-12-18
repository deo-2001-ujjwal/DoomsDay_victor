import React, { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { LayoutGrid, Table as TableIcon, Search } from "lucide-react";
import api, { formatINR } from "../services/api";
import { useAppStore } from "../stores/appStore";
import { StatusBadge } from "../components/StatusBadge";
import { MachineSvg } from "../components/MachineSvg";

export const MachineExplorerPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const selectedFacilityId = useAppStore((s) => s.selectedFacilityId);
  const [machines, setMachines] = useState<any[]>([]);
  const [view, setView] = useState<"grid" | "table">("grid");
  const [statusFilter, setStatusFilter] = useState(searchParams.get("status") || "All");
  const [catFilter, setCatFilter] = useState("All");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    setLoading(true);
    api
      .get("/machines", {
        params: {
          status: statusFilter !== "All" ? statusFilter : undefined,
          category: catFilter !== "All" ? catFilter : undefined,
          facility_id: selectedFacilityId || undefined,
          search: search || undefined,
        },
      })
      .then((r) => setMachines(r.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [statusFilter, catFilter, selectedFacilityId, search]);

  const statuses = ["All", "Healthy", "Warning", "Critical", "Offline", "Under Maintenance"];
  const categories = ["All", "CNC", "Motor", "Pump", "Compressor", "Conveyor", "Inspection", "Packaging"];

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold">Machine Explorer</h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Interactive inventory of all monitored industrial assets ({machines.length} shown)
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setView("grid")}
            className={`p-2 rounded-lg border cursor-pointer ${view === "grid" ? "bg-white/10" : "opacity-60"}`}
            style={{ borderColor: "var(--border-subtle)" }}
          >
            <LayoutGrid className="w-4 h-4" />
          </button>
          <button
            onClick={() => setView("table")}
            className={`p-2 rounded-lg border cursor-pointer ${view === "table" ? "bg-white/10" : "opacity-60"}`}
            style={{ borderColor: "var(--border-subtle)" }}
          >
            <TableIcon className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="titan-panel rounded-xl p-3 flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg border flex-1 min-w-[200px]" style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-primary)" }}>
          <Search className="w-4 h-4" style={{ color: "var(--text-muted)" }} />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by ID, name, or category..."
            className="bg-transparent text-xs outline-none flex-1"
          />
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="text-xs px-3 py-1.5 rounded-lg border outline-none cursor-pointer"
          style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
        >
          {statuses.map((s) => (
            <option key={s} value={s}>
              Status: {s}
            </option>
          ))}
        </select>

        <select
          value={catFilter}
          onChange={(e) => setCatFilter(e.target.value)}
          className="text-xs px-3 py-1.5 rounded-lg border outline-none cursor-pointer"
          style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
        >
          {categories.map((c) => (
            <option key={c} value={c}>
              Category: {c}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 animate-pulse">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-44 rounded-xl bg-white/5" />
          ))}
        </div>
      ) : view === "grid" ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {machines.map((m) => (
            <div
              key={m.machine_code}
              onClick={() => navigate(`/machines/${m.machine_code}`)}
              className="titan-panel rounded-xl p-4 cursor-pointer hover:translate-y-[-2px] transition-transform"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <MachineSvg category={m.category} size={48} />
                  <div>
                    <div className="font-mono-tech text-xs font-bold" style={{ color: "var(--accent-secondary)" }}>
                      {m.machine_code} • Type {m.machine_type}
                    </div>
                    <div className="font-semibold text-sm">{m.name}</div>
                    <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      {m.category}
                    </div>
                  </div>
                </div>
                <StatusBadge status={m.status} />
              </div>

              <div className="grid grid-cols-3 gap-2 mt-4 pt-3 border-t text-xs" style={{ borderColor: "var(--border-subtle)" }}>
                <div>
                  <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>Health</div>
                  <div className="font-mono-tech font-bold">{m.health_score.toFixed(1)}%</div>
                </div>
                <div>
                  <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>Failure Risk</div>
                  <div className="font-mono-tech font-bold text-red-400">{(m.failure_risk * 100).toFixed(1)}%</div>
                </div>
                <div>
                  <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>Exposure</div>
                  <div className="font-mono-tech font-semibold">{formatINR(m.estimated_financial_exposure_inr)}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="titan-panel rounded-xl overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b uppercase text-[10px]" style={{ borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}>
              <tr>
                <th className="p-3">ID</th>
                <th className="p-3">Name</th>
                <th className="p-3">Category</th>
                <th className="p-3">Status</th>
                <th className="p-3">Health</th>
                <th className="p-3">Failure Risk</th>
                <th className="p-3">Anomalies</th>
                <th className="p-3">Exposure (INR)</th>
              </tr>
            </thead>
            <tbody>
              {machines.map((m) => (
                <tr
                  key={m.machine_code}
                  onClick={() => navigate(`/machines/${m.machine_code}`)}
                  className="border-b last:border-0 hover:bg-white/5 cursor-pointer"
                  style={{ borderColor: "var(--border-subtle)" }}
                >
                  <td className="p-3 font-mono-tech font-bold">{m.machine_code}</td>
                  <td className="p-3 font-medium">{m.name}</td>
                  <td className="p-3">{m.category}</td>
                  <td className="p-3"><StatusBadge status={m.status} /></td>
                  <td className="p-3 font-mono-tech">{m.health_score.toFixed(1)}%</td>
                  <td className="p-3 font-mono-tech text-red-400">{(m.failure_risk * 100).toFixed(1)}%</td>
                  <td className="p-3 font-mono-tech">{m.active_anomalies}</td>
                  <td className="p-3 font-mono-tech">{formatINR(m.estimated_financial_exposure_inr)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
