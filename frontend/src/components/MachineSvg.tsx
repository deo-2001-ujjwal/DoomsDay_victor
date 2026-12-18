import React from "react";
import { useAppStore } from "../stores/appStore";

export const MachineSvg: React.FC<{ category: string; size?: number }> = ({
  category,
  size = 56,
}) => {
  const theme = useAppStore((s) => s.theme);
  const primary = theme === "stark" ? "#E1062C" : "#00C878";
  const accent = theme === "stark" ? "#51E5FF" : "#9AFFCE";
  const metal = theme === "stark" ? "#D4A853" : "#AAB7B3";

  const cat = category.toLowerCase();

  if (cat.includes("cnc")) {
    return (
      <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
        <rect x="8" y="10" width="48" height="44" rx="4" stroke={metal} strokeWidth="2" fill="rgba(255,255,255,0.03)" />
        <rect x="14" y="16" width="24" height="20" rx="2" stroke={accent} strokeWidth="1.5" />
        <path d="M26 16V28M22 28H30" stroke={primary} strokeWidth="2" strokeLinecap="round" />
        <rect x="42" y="18" width="8" height="16" rx="1" stroke={primary} strokeWidth="1.5" />
        <path d="M14 44H50" stroke={metal} strokeWidth="2" />
      </svg>
    );
  }
  if (cat.includes("pump")) {
    return (
      <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
        <circle cx="32" cy="34" r="16" stroke={metal} strokeWidth="2" />
        <circle cx="32" cy="34" r="8" stroke={accent} strokeWidth="1.8" strokeDasharray="4 3" />
        <path d="M32 18V8H44M10 34H16M48 34H54" stroke={primary} strokeWidth="2.2" strokeLinecap="round" />
        <rect x="20" y="50" width="24" height="4" rx="1" fill={metal} />
      </svg>
    );
  }
  if (cat.includes("compressor")) {
    return (
      <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
        <rect x="10" y="20" width="32" height="24" rx="10" stroke={metal} strokeWidth="2" />
        <circle cx="50" cy="32" r="8" stroke={primary} strokeWidth="2" />
        <path d="M18 28H34M18 36H34" stroke={accent} strokeWidth="1.5" />
        <path d="M18 44V52M34 44V52" stroke={metal} strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }
  if (cat.includes("conveyor")) {
    return (
      <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
        <rect x="8" y="28" width="48" height="12" rx="6" stroke={metal} strokeWidth="2" />
        <circle cx="16" cy="34" r="3" fill={primary} />
        <circle cx="32" cy="34" r="3" fill={accent} />
        <circle cx="48" cy="34" r="3" fill={primary} />
        <rect x="20" y="16" width="12" height="10" rx="1" stroke={accent} strokeWidth="1.5" />
        <path d="M16 40V50M48 40V50" stroke={metal} strokeWidth="2" />
      </svg>
    );
  }
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none">
      <circle cx="32" cy="32" r="18" stroke={metal} strokeWidth="2" />
      <circle cx="32" cy="32" r="10" stroke={primary} strokeWidth="2" strokeDasharray="5 3" />
      <circle cx="32" cy="32" r="4" fill={accent} />
      <path d="M32 8V14M32 50V56M8 32H14M50 32H56" stroke={metal} strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
};
