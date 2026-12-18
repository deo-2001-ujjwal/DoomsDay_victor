import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, ArrowRight, X } from "lucide-react";
import { useAppStore } from "../stores/appStore";

const ROUTES = [
  { label: "01. Overview — Command Center", path: "/" },
  { label: "02. Machine Explorer", path: "/machines" },
  { label: "03. Live Simulation", path: "/live-simulation" },
  { label: "04. Factory Dependency Map", path: "/dependencies" },
  { label: "05. Failure Prediction", path: "/predictions" },
  { label: "06. Anomaly Detection", path: "/anomalies" },
  { label: "07. Explainable AI", path: "/xai" },
  { label: "08. What-If Laboratory", path: "/what-if" },
  { label: "09. Historical Failure Replay", path: "/replay" },
  { label: "10. Maintenance Planner", path: "/maintenance" },
  { label: "11. Financial Intelligence", path: "/financial" },
  { label: "12. Work Orders", path: "/work-orders" },
  { label: "13. Data Center", path: "/data-center" },
  { label: "14. Maintenance Documents", path: "/documents" },
  { label: "15. AI Copilot — TITAN CORE", path: "/copilot" },
  { label: "16. Reports (PDF & Excel)", path: "/reports" },
  { label: "17. Settings", path: "/settings" },
  { label: "18. Model Performance", path: "/model-performance" },
];

export const CommandPalette: React.FC = () => {
  const open = useAppStore((s) => s.commandPaletteOpen);
  const setOpen = useAppStore((s) => s.setCommandPaletteOpen);
  const [query, setQuery] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen(!open);
      } else if (e.key === "Escape" && open) {
        setOpen(false);
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [open, setOpen]);

  if (!open) return null;

  const filtered = ROUTES.filter((r) => r.label.toLowerCase().includes(query.toLowerCase()));

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center pt-24 px-4"
      style={{ backgroundColor: "rgba(0,0,0,0.7)", backdropFilter: "blur(6px)" }}
      onClick={() => setOpen(false)}
    >
      <div
        className="w-full max-w-lg rounded-xl overflow-hidden titan-panel"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-3 px-4 py-3 border-b" style={{ borderColor: "var(--border-subtle)" }}>
          <Search className="w-4 h-4" style={{ color: "var(--accent-secondary)" }} />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to module or search (e.g. What-If, Financial, M-102)..."
            className="flex-1 bg-transparent outline-none text-sm"
            style={{ color: "var(--text-primary)" }}
          />
          <button onClick={() => setOpen(false)} className="cursor-pointer" style={{ color: "var(--text-muted)" }}>
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-80 overflow-y-auto titan-scrollbar p-2">
          {filtered.map((item) => (
            <button
              key={item.path}
              onClick={() => {
                navigate(item.path);
                setOpen(false);
                setQuery("");
              }}
              className="w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm text-left transition-colors hover:bg-white/5 cursor-pointer"
            >
              <span>{item.label}</span>
              <ArrowRight className="w-3.5 h-3.5" style={{ color: "var(--accent-secondary)" }} />
            </button>
          ))}
          {query.trim().toUpperCase().startsWith("M-") && (
            <button
              onClick={() => {
                navigate(`/machines/${query.trim().toUpperCase()}`);
                setOpen(false);
                setQuery("");
              }}
              className="w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm text-left transition-colors hover:bg-white/5 cursor-pointer"
              style={{ color: "var(--accent-secondary)" }}
            >
              <span>Open Machine Detail: {query.trim().toUpperCase()}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
