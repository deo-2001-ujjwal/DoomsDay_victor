import React from "react";
import { FileDown, FileSpreadsheet, FileText } from "lucide-react";

const REPORT_TYPES = [
  { id: "factory_health", title: "Factory Health Summary", desc: "Fleet-wide health scores, status distribution, and failure risk summary." },
  { id: "anomaly_report", title: "Anomaly Detection Report", desc: "All active and resolved anomalies with severity, deviations, and actions." },
  { id: "maintenance_schedule", title: "Maintenance Schedule & Work Orders", desc: "Prioritized maintenance tasks, technicians, and INR cost estimates." },
  { id: "model_evaluation", title: "ML Model Evaluation Report", desc: "Held-out test metrics (F1, ROC-AUC, PR-AUC, Brier Score) and limitations." },
];

export const ReportsPage: React.FC = () => {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-2xl font-bold flex items-center gap-2">
          <FileDown className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
          <span>Reports & Exports</span>
        </h1>
        <p className="text-xs" style={{ color: "var(--text-muted)" }}>
          Generate print-ready PDF (ReportLab) and Excel (OpenPyXL) reports with TITAN AI branding, model versions, and data source disclosures.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {REPORT_TYPES.map((rt) => (
          <div key={rt.id} className="titan-panel rounded-xl p-5 flex flex-col justify-between gap-4">
            <div>
              <h2 className="font-semibold text-base">{rt.title}</h2>
              <p className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>{rt.desc}</p>
            </div>
            <div className="flex items-center gap-2.5">
              <a
                href={`/api/knowledge/reports/download?report_type=${rt.id}&format=pdf`}
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold text-white"
                style={{ backgroundColor: "var(--accent-primary)" }}
              >
                <FileText className="w-4 h-4" />
                <span>Download PDF</span>
              </a>
              <a
                href={`/api/knowledge/reports/download?report_type=${rt.id}&format=xlsx`}
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg border text-xs font-semibold hover:bg-white/5"
                style={{ borderColor: "var(--border-subtle)" }}
              >
                <FileSpreadsheet className="w-4 h-4" />
                <span>Download Excel</span>
              </a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
