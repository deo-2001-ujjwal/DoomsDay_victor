import React, { useEffect, useState } from "react";
import { BarChart3, RefreshCw, CheckCircle2 } from "lucide-react";
import api from "../services/api";

export const ModelPerformancePage: React.FC = () => {
  const [models, setModels] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);

  const load = () => {
    api.get("/ml/models").then((r) => setModels(r.data)).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleActivate = async (id: number) => {
    await api.post(`/ml/models/${id}/activate`);
    load();
  };

  const handleRetrain = async () => {
    setBusy(true);
    try {
      await api.post("/ml/retrain");
      load();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <BarChart3 className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
            <span>ML Model Performance & Governance</span>
          </h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Held-out test evaluation metrics. Zero target leakage (identifiers and failure indicators removed from features).
          </p>
        </div>

        <button
          onClick={handleRetrain}
          disabled={busy}
          className="flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold text-white cursor-pointer"
          style={{ backgroundColor: "var(--accent-primary)" }}
        >
          <RefreshCw className={`w-4 h-4 ${busy ? "animate-spin" : ""}`} />
          <span>{busy ? "Retraining..." : "Retrain AI4I Models"}</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {models.map((m) => (
          <div key={m.id} className="titan-panel rounded-xl p-5 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-sm">{m.name}</span>
                  {m.is_active && (
                    <span className="flex items-center gap-1 text-[10px] px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                      <CheckCircle2 className="w-3 h-3" /> ACTIVE
                    </span>
                  )}
                </div>
                <div className="text-[11px] font-mono-tech mt-0.5" style={{ color: "var(--text-muted)" }}>
                  {m.algorithm} • {m.task_type} • Dataset: {m.dataset_name} {m.is_synthetic_data ? "(Synthetic)" : ""}
                </div>
              </div>
              {!m.is_active && m.task_type === "failure_classification" && (
                <button
                  onClick={() => handleActivate(m.id)}
                  className="px-2.5 py-1 rounded border text-xs hover:bg-white/5 cursor-pointer"
                  style={{ borderColor: "var(--border-subtle)" }}
                >
                  Activate
                </button>
              )}
            </div>

            {m.metrics && m.task_type === "failure_classification" && (
              <div className="grid grid-cols-4 gap-2 text-xs pt-2 border-t" style={{ borderColor: "var(--border-subtle)" }}>
                <div><div className="text-[10px]" style={{ color: "var(--text-muted)" }}>Precision</div><div className="font-mono-tech font-bold">{m.metrics.precision}</div></div>
                <div><div className="text-[10px]" style={{ color: "var(--text-muted)" }}>Recall</div><div className="font-mono-tech font-bold">{m.metrics.recall}</div></div>
                <div><div className="text-[10px]" style={{ color: "var(--text-muted)" }}>F1 Score</div><div className="font-mono-tech font-bold" style={{ color: "var(--accent-secondary)" }}>{m.metrics.f1_score}</div></div>
                <div><div className="text-[10px]" style={{ color: "var(--text-muted)" }}>ROC-AUC</div><div className="font-mono-tech font-bold">{m.metrics.roc_auc}</div></div>
                <div><div className="text-[10px]" style={{ color: "var(--text-muted)" }}>PR-AUC</div><div className="font-mono-tech font-bold">{m.metrics.pr_auc}</div></div>
                <div><div className="text-[10px]" style={{ color: "var(--text-muted)" }}>FPR</div><div className="font-mono-tech font-bold">{m.metrics.false_positive_rate}</div></div>
                <div><div className="text-[10px]" style={{ color: "var(--text-muted)" }}>Brier</div><div className="font-mono-tech font-bold">{m.metrics.brier_score}</div></div>
                {m.metrics.confusion_matrix && (
                  <div>
                    <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>CM (TP/FP)</div>
                    <div className="font-mono-tech font-bold">{m.metrics.confusion_matrix.tp}/{m.metrics.confusion_matrix.fp}</div>
                  </div>
                )}
              </div>
            )}

            {m.metrics && m.task_type === "rul_regression" && (
              <div className="grid grid-cols-2 gap-2 text-xs pt-2 border-t" style={{ borderColor: "var(--border-subtle)" }}>
                <div><div className="text-[10px]" style={{ color: "var(--text-muted)" }}>Test MAE (cycles)</div><div className="font-mono-tech font-bold">{m.metrics.mae}</div></div>
                <div><div className="text-[10px]" style={{ color: "var(--text-muted)" }}>Test RMSE (cycles)</div><div className="font-mono-tech font-bold">{m.metrics.rmse}</div></div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
