import React from "react";
import { CheckCircle2, AlertTriangle, XOctagon, PowerOff, Wrench, HelpCircle } from "lucide-react";

const STATUS_META: Record<
  string,
  { color: string; bg: string; border: string; Icon: React.FC<{ className?: string }> }
> = {
  Healthy: {
    color: "#10B981",
    bg: "rgba(16, 185, 129, 0.14)",
    border: "rgba(16, 185, 129, 0.45)",
    Icon: CheckCircle2,
  },
  Warning: {
    color: "#F59E0B",
    bg: "rgba(245, 158, 11, 0.14)",
    border: "rgba(245, 158, 11, 0.45)",
    Icon: AlertTriangle,
  },
  Critical: {
    color: "#EF4444",
    bg: "rgba(239, 68, 68, 0.16)",
    border: "rgba(239, 68, 68, 0.5)",
    Icon: XOctagon,
  },
  Offline: {
    color: "#9CA3AF",
    bg: "rgba(107, 114, 128, 0.16)",
    border: "rgba(107, 114, 128, 0.45)",
    Icon: PowerOff,
  },
  "Under Maintenance": {
    color: "#3B82F6",
    bg: "rgba(59, 130, 246, 0.14)",
    border: "rgba(59, 130, 246, 0.45)",
    Icon: Wrench,
  },
  "Insufficient Data": {
    color: "#A855F7",
    bg: "rgba(168, 85, 247, 0.14)",
    border: "rgba(168, 85, 247, 0.45)",
    Icon: HelpCircle,
  },
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const meta = STATUS_META[status] || STATUS_META["Insufficient Data"];
  const { Icon } = meta;
  return (
    <span
      className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded text-xs font-medium tracking-wide"
      style={{
        color: meta.color,
        backgroundColor: meta.bg,
        border: `1px solid ${meta.border}`,
      }}
    >
      <Icon className="w-3.5 h-3.5 shrink-0" />
      <span>{status}</span>
    </span>
  );
};
