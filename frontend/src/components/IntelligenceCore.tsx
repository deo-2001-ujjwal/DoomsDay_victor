import React from "react";
import { useAppStore } from "../stores/appStore";

interface CoreProps {
  fleetHealth: number;
  availabilityPct: number;
  activeWarnings: number;
  criticalAssets: number;
  dataCoveragePct: number;
  compliancePct: number;
  size?: number;
  label?: string;
}

export const IntelligenceCore: React.FC<CoreProps> = ({
  fleetHealth,
  availabilityPct,
  activeWarnings,
  criticalAssets,
  dataCoveragePct,
  compliancePct,
  size = 240,
  label = "FLEET HEALTH",
}) => {
  const theme = useAppStore((s) => s.theme);
  const reducedMotion = useAppStore((s) => s.reducedMotion);

  const primary = theme === "stark" ? "#E1062C" : "#00C878";
  const energy = theme === "stark" ? "#FF304F" : "#39FF88";
  const secondary = theme === "stark" ? "#51E5FF" : "#9AFFCE";
  const metal = theme === "stark" ? "#D4A853" : "#AAB7B3";

  const radius = 84;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - Math.max(0, Math.min(100, fleetHealth)) / 100);

  return (
    <div className="flex flex-col items-center gap-4">
      <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} viewBox="0 0 220 220" className="overflow-visible">
          <defs>
            <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor={secondary} stopOpacity="0.22" />
              <stop offset="60%" stopColor={primary} stopOpacity="0.08" />
              <stop offset="100%" stopColor={primary} stopOpacity="0" />
            </radialGradient>
          </defs>

          <circle cx="110" cy="110" r="105" fill="url(#coreGlow)" />

          {/* Outer mechanical tick ring */}
          <circle
            cx="110"
            cy="110"
            r="100"
            fill="none"
            stroke={metal}
            strokeOpacity="0.35"
            strokeWidth="1.5"
            strokeDasharray="3 7"
            className={!reducedMotion ? "origin-center animate-spin" : ""}
            style={{ animationDuration: "36s" }}
          />

          {/* Secondary rotating energy ring */}
          <circle
            cx="110"
            cy="110"
            r="92"
            fill="none"
            stroke={secondary}
            strokeOpacity="0.45"
            strokeWidth="2"
            strokeDasharray="24 14 8 14"
            className={!reducedMotion ? "origin-center animate-spin" : ""}
            style={{ animationDuration: "20s", animationDirection: "reverse" }}
          />

          {/* Health progress track */}
          <circle
            cx="110"
            cy="110"
            r={radius}
            fill="none"
            stroke="rgba(255,255,255,0.07)"
            strokeWidth="10"
          />

          {/* Health progress arc */}
          <circle
            cx="110"
            cy="110"
            r={radius}
            fill="none"
            stroke={energy}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            transform="rotate(-90 110 110)"
            style={{ transition: "stroke-dashoffset 0.8s ease, stroke 0.35s ease" }}
          />

          {/* Inner reactor/hex ring */}
          {theme === "stark" ? (
            <circle cx="110" cy="110" r="64" fill="none" stroke={primary} strokeWidth="1.5" strokeOpacity="0.6" />
          ) : (
            <polygon
              points="110,46 165,78 165,142 110,174 55,142 55,78"
              fill="none"
              stroke={primary}
              strokeWidth="1.5"
              strokeOpacity="0.6"
            />
          )}
        </svg>

        {/* Center Readout */}
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center pointer-events-none">
          <span className="font-mono-tech text-3xl font-bold tracking-tight" style={{ color: "var(--text-primary)" }}>
            {fleetHealth.toFixed(1)}%
          </span>
          <span
            className="font-orbitron text-[10px] tracking-[0.2em] mt-1 font-semibold"
            style={{ color: secondary }}
          >
            {label}
          </span>
        </div>
      </div>

      {/* Surrounding telemetry metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 w-full text-center">
        {[
          { k: "AVAILABILITY", v: `${availabilityPct}%` },
          { k: "WARNINGS", v: String(activeWarnings) },
          { k: "CRITICAL", v: String(criticalAssets) },
          { k: "COVERAGE", v: `${dataCoveragePct}%` },
          { k: "COMPLIANCE", v: `${compliancePct}%` },
        ].map((item) => (
          <div
            key={item.k}
            className="px-2 py-1.5 rounded border text-xs"
            style={{
              backgroundColor: "rgba(255,255,255,0.02)",
              borderColor: "var(--border-subtle)",
            }}
          >
            <div className="text-[10px] tracking-wider" style={{ color: "var(--text-muted)" }}>
              {item.k}
            </div>
            <div className="font-mono-tech font-semibold mt-0.5">{item.v}</div>
          </div>
        ))}
      </div>
    </div>
  );
};
