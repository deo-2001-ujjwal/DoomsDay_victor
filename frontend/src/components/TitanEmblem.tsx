import React from "react";
import { useAppStore } from "../stores/appStore";

export const TitanEmblem: React.FC<{ size?: number; spinning?: boolean }> = ({
  size = 36,
  spinning = false,
}) => {
  const theme = useAppStore((s) => s.theme);
  const reducedMotion = useAppStore((s) => s.reducedMotion);
  const primary = theme === "stark" ? "#E1062C" : "#00C878";
  const secondary = theme === "stark" ? "#51E5FF" : "#9AFFCE";
  const metal = theme === "stark" ? "#D4A853" : "#AAB7B3";

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="shrink-0"
    >
      <circle
        cx="32"
        cy="32"
        r="29"
        stroke={primary}
        strokeWidth="2"
        strokeDasharray="10 4"
        className={spinning && !reducedMotion ? "origin-center animate-spin" : ""}
        style={{ animationDuration: "8s" }}
      />
      <circle cx="32" cy="32" r="23" stroke={secondary} strokeWidth="1.2" strokeOpacity="0.65" />
      <path d="M16 20H48V26H35.5V48H28.5V26H16V20Z" fill={metal} />
      <path d="M19 22H45" stroke={primary} strokeWidth="1.5" />
      <circle cx="32" cy="32" r="3" fill={secondary} />
      <path d="M8 32H14M50 32H56M32 8V14M32 50V56" stroke={primary} strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
};
