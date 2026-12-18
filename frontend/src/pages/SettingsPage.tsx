import React, { useEffect, useState } from "react";
import { Settings } from "lucide-react";
import { useAppStore } from "../stores/appStore";
import api from "../services/api";

export const SettingsPage: React.FC = () => {
  const { theme, setTheme, reducedMotion, setReducedMotion, alertThreshold, setAlertThreshold, user } = useAppStore();
  const [auditLogs, setAuditLogs] = useState<any[]>([]);

  useEffect(() => {
    api.get("/auth/audit-logs?limit=15").then((r) => setAuditLogs(r.data)).catch(() => {});
  }, []);

  return (
    <div className="space-y-5 max-w-4xl">
      <div>
        <h1 className="font-display text-2xl font-bold flex items-center gap-2">
          <Settings className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
          <span>System Settings & Governance</span>
        </h1>
        <p className="text-xs" style={{ color: "var(--text-muted)" }}>
          Configure visual theme, accessibility, alert thresholds, and view audit logs
        </p>
      </div>

      <div className="titan-panel rounded-xl p-5 space-y-4 text-xs">
        <div className="flex items-center justify-between">
          <div>
            <div className="font-semibold text-sm">Visual Intelligence Theme</div>
            <div style={{ color: "var(--text-muted)" }}>Switch between Stark Mode (Red/Cyan) and Doom Mode (Emerald/Silver)</div>
          </div>
          <div className="flex gap-2">
            <button onClick={() => setTheme("stark")} className={`px-3 py-1.5 rounded border cursor-pointer ${theme === "stark" ? "bg-red-600 text-white" : ""}`} style={{ borderColor: "var(--border-subtle)" }}>
              STARK MODE
            </button>
            <button onClick={() => setTheme("doom")} className={`px-3 py-1.5 rounded border cursor-pointer ${theme === "doom" ? "bg-emerald-600 text-black font-bold" : ""}`} style={{ borderColor: "var(--border-subtle)" }}>
              DOOM MODE
            </button>
          </div>
        </div>

        <div className="flex items-center justify-between pt-3 border-t" style={{ borderColor: "var(--border-subtle)" }}>
          <div>
            <div className="font-semibold text-sm">Reduced Motion</div>
            <div style={{ color: "var(--text-muted)" }}>Disable continuous ring rotations and graph edge animations</div>
          </div>
          <input type="checkbox" checked={reducedMotion} onChange={(e) => setReducedMotion(e.target.checked)} className="w-4 h-4" />
        </div>

        <div className="flex items-center justify-between pt-3 border-t" style={{ borderColor: "var(--border-subtle)" }}>
          <div>
            <div className="font-semibold text-sm">Global Failure Alert Threshold</div>
            <div style={{ color: "var(--text-muted)" }}>Minimum predicted probability to trigger a failure warning</div>
          </div>
          <div className="flex items-center gap-2">
            <input type="range" min="0.1" max="0.9" step="0.05" value={alertThreshold} onChange={(e) => setAlertThreshold(Number(e.target.value))} />
            <span className="font-mono-tech font-bold">{(alertThreshold * 100).toFixed(0)}%</span>
          </div>
        </div>
      </div>

      {auditLogs.length > 0 && (
        <div className="titan-panel rounded-xl p-5">
          <div className="text-xs font-orbitron tracking-widest mb-3" style={{ color: "var(--accent-secondary)" }}>
            AUDIT LOGS ({user?.role})
          </div>
          <div className="space-y-1.5 text-xs font-mono-tech">
            {auditLogs.map((l) => (
              <div key={l.id} className="flex justify-between py-1 border-b last:border-0" style={{ borderColor: "var(--border-subtle)" }}>
                <span>{l.action} — {l.resource}</span>
                <span style={{ color: "var(--text-muted)" }}>{new Date(l.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
