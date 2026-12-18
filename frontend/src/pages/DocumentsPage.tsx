import React, { useEffect, useState } from "react";
import { FileText, Upload, Check, X } from "lucide-react";
import api from "../services/api";

export const DocumentsPage: React.FC = () => {
  const [docs, setDocs] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);

  const load = () => {
    api.get("/knowledge/documents").then((r) => setDocs(r.data)).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleUpload = async (file: File) => {
    setBusy(true);
    const form = new FormData();
    form.append("file", file);
    try {
      await api.post("/knowledge/documents/upload", form, { headers: { "Content-Type": "multipart/form-data" } });
      load();
    } finally {
      setBusy(false);
    }
  };

  const handleReview = async (id: number, status: string) => {
    await api.post(`/knowledge/documents/${id}/review?status=${status}`);
    load();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <FileText className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
            <span>Maintenance Document Intelligence</span>
          </h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Upload PDF, TXT, or Excel maintenance logs & manuals. Extracted fields require human review before approval.
          </p>
        </div>

        <label className="flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold text-white cursor-pointer" style={{ backgroundColor: "var(--accent-primary)" }}>
          <Upload className="w-4 h-4" />
          <span>{busy ? "Extracting..." : "Upload Document"}</span>
          <input type="file" accept=".pdf,.txt,.xlsx,.xls,.log,.md" className="hidden" onChange={(e) => e.target.files?.[0] && handleUpload(e.target.files[0])} />
        </label>
      </div>

      {docs.length === 0 ? (
        <div className="titan-panel rounded-xl p-10 text-center text-xs" style={{ color: "var(--text-muted)" }}>
          No maintenance documents uploaded yet. Upload a PDF, TXT, or Excel maintenance report to extract machine IDs, symptoms, downtime, and repair costs.
        </div>
      ) : (
        <div className="space-y-3">
          {docs.map((d) => (
            <div key={d.id} className="titan-panel rounded-xl p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-semibold text-sm">{d.filename}</span>
                  <span className="ml-2 font-mono-tech text-[11px] px-2 py-0.5 rounded bg-white/10">{d.file_type}</span>
                  <span className="ml-2 font-mono-tech text-[11px]" style={{ color: "var(--accent-secondary)" }}>
                    Confidence: {(d.extraction_confidence * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono-tech">{d.review_status}</span>
                  {d.review_status === "Pending Review" && (
                    <>
                      <button onClick={() => handleReview(d.id, "Approved")} className="p-1.5 rounded bg-emerald-600 text-white cursor-pointer" title="Approve">
                        <Check className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={() => handleReview(d.id, "Rejected")} className="p-1.5 rounded bg-red-600 text-white cursor-pointer" title="Reject">
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs">
                {Object.entries(d.extracted_fields || {}).map(([k, v]) => (
                  <div key={k} className="p-2 rounded border" style={{ borderColor: "var(--border-subtle)" }}>
                    <div className="text-[10px] uppercase" style={{ color: "var(--text-muted)" }}>{k.replace(/_/g, " ")}</div>
                    <div className="font-mono-tech text-xs truncate">{v !== null && v !== "" ? String(v) : "-"}</div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
