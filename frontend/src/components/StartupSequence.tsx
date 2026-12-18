import React, { useEffect, useState } from "react";
import { TitanEmblem } from "./TitanEmblem";
import { useAppStore } from "../stores/appStore";
import api from "../services/api";

const STEPS = [
  "INITIALIZING TITAN CORE",
  "LOADING PREDICTION MODELS",
  "SYNCHRONIZING INDUSTRIAL DATA",
  "SYSTEM READY",
];

export const StartupSequence: React.FC<{ onComplete: () => void }> = ({ onComplete }) => {
  const [stepIdx, setStepIdx] = useState(0);
  const [backendOk, setBackendOk] = useState<boolean | null>(null);
  const reducedMotion = useAppStore((s) => s.reducedMotion);

  useEffect(() => {
    if (reducedMotion) {
      onComplete();
      return;
    }

    let cancelled = false;
    api
      .get("/health")
      .then(() => {
        if (!cancelled) setBackendOk(true);
      })
      .catch(() => {
        if (!cancelled) setBackendOk(false);
      });

    const t1 = setTimeout(() => setStepIdx(1), 500);
    const t2 = setTimeout(() => setStepIdx(2), 1050);
    const t3 = setTimeout(() => setStepIdx(3), 1600);
    const t4 = setTimeout(() => {
      if (!cancelled) onComplete();
    }, 2200);

    return () => {
      cancelled = true;
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(t3);
      clearTimeout(t4);
    };
  }, [onComplete, reducedMotion]);

  return (
    <div
      className="fixed inset-0 z-50 flex flex-col items-center justify-center titan-grid-bg"
      style={{ backgroundColor: "var(--bg-primary)" }}
    >
      <div className="flex flex-col items-center gap-6 max-w-md w-full px-6 text-center">
        <TitanEmblem size={96} spinning />
        <div>
          <h1 className="font-orbitron text-2xl font-bold tracking-[0.25em]">TITAN AI</h1>
          <p className="text-xs tracking-[0.18em] mt-1" style={{ color: "var(--text-muted)" }}>
            PREDICTIVE MAINTENANCE INTELLIGENCE SYSTEM
          </p>
        </div>

        <div className="w-full h-1.5 rounded-full overflow-hidden" style={{ backgroundColor: "var(--bg-panel)" }}>
          <div
            className="h-full transition-all duration-500"
            style={{
              width: `${((stepIdx + 1) / STEPS.length) * 100}%`,
              backgroundColor: "var(--accent-energy)",
            }}
          />
        </div>

        <div className="font-mono-tech text-xs tracking-widest" style={{ color: "var(--accent-secondary)" }}>
          {stepIdx === 3 && backendOk === false
            ? "BACKEND OFFLINE — STARTING UI SHELL"
            : STEPS[stepIdx]}
        </div>

        <button
          onClick={onComplete}
          className="text-xs px-3 py-1 rounded border transition-opacity hover:opacity-80 cursor-pointer"
          style={{ borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}
        >
          Skip Intro
        </button>
      </div>
    </div>
  );
};
