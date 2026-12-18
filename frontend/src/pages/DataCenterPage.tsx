import React, { useEffect, useState } from "react";
import { UploadCloud, Database, CheckCircle2, AlertCircle } from "lucide-react";
import api from "../services/api";

const TARGET_FIELDS = [
  "",
  "machine_id",
  "timestamp",
  "machine_type",
  "air_temperature",
  "process_temperature",
  "rotational_speed",
  "torque",
  "tool_wear",
  "vibration",
  "production_load",
  "energy_consumption",
  "failure_status",
];

export const DataCenterPage: React.FC = () => {
  const [datasets, setDatasets] = useState<any[]>([]);
  const [uploadResult, setUploadResult] = useState<any>(null);
  const [mappings, setMappings] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  const loadDatasets = () => {
    api.get("/datasets").then((r) => setDatasets(r.data)).catch(() => {});
  };

  useEffect(() => {
    loadDatasets();
  }, []);

  const handleFileUpload = async (file: File) => {
    setBusy(true);
    setMsg("");
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await api.post("/datasets/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setUploadResult(res.data);
      const mapObj: Record<string, string> = {};
      for (const m of res.data.mappings) {
        mapObj[m.source_column] = m.target_field || "";
      }
      setMappings(mapObj);
      loadDatasets();
    } catch (err: any) {
      setMsg(err?.response?.data?.detail || "Upload failed");
    } finally {
      setBusy(false);
    }
  };

  const handleConfirm = async () => {
    if (!uploadResult) return;
    setBusy(true);
    try {
      const cleanMap: Record<string, string | null> = {};
      Object.entries(mappings).forEach(([k, v]) => {
        cleanMap[k] = v || null;
      });
      const res = await api.post(`/datasets/${uploadResult.dataset_id}/confirm`, { mappings: cleanMap });
      setMsg(`Dataset processed cleanly (${res.data.ingested_rows} telemetry rows stored).`);
      setUploadResult(null);
      loadDatasets();
    } finally {
      setBusy(false);
    }
  };

  const handleLoadSample = async () => {
    setBusy(true);
    try {
      const res = await api.post("/datasets/load-sample");
      setMsg(`Loaded sample dataset: ${res.data.filename} (${res.data.row_count} rows, synthetic demo).`);
      loadDatasets();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold">Industrial Data Center</h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Ingest CSV, XLSX, or JSON datasets with automated schema mapping, quality scoring, and ML compatibility verification
          </p>
        </div>
        <button
          onClick={handleLoadSample}
          disabled={busy}
          className="px-4 py-2 rounded-lg text-xs font-semibold text-white cursor-pointer"
          style={{ backgroundColor: "var(--accent-primary)" }}
        >
          Load Sample AI4I Dataset
        </button>
      </div>

      {msg && (
        <div className="p-3 rounded-lg border text-xs flex items-center gap-2 border-emerald-500/40 bg-emerald-500/10 text-emerald-300">
          <CheckCircle2 className="w-4 h-4" />
          <span>{msg}</span>
        </div>
      )}

      {/* Drag and Drop Upload */}
      <label
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          if (e.dataTransfer.files[0]) handleFileUpload(e.dataTransfer.files[0]);
        }}
        className="titan-panel rounded-xl p-8 flex flex-col items-center justify-center text-center border-dashed cursor-pointer"
      >
        <UploadCloud className="w-10 h-10 mb-2" style={{ color: "var(--accent-secondary)" }} />
        <div className="text-sm font-semibold">Drag & drop CSV, XLSX, or JSON industrial telemetry</div>
        <div className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>
          Or click to browse local files. Missing features are never fabricated.
        </div>
        <input
          type="file"
          accept=".csv,.xlsx,.xls,.json"
          className="hidden"
          onChange={(e) => e.target.files?.[0] && handleFileUpload(e.target.files[0])}
        />
      </label>

      {/* Mapping & Compatibility Review */}
      {uploadResult && (
        <div className="titan-panel rounded-xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-bold">Review & Confirm: {uploadResult.filename}</h2>
              <div className="text-xs font-mono-tech mt-0.5" style={{ color: "var(--text-muted)" }}>
                Rows: {uploadResult.row_count} | Cols: {uploadResult.column_count} | Missing: {uploadResult.missing_count} | Duplicates: {uploadResult.duplicate_count} | Quality Score:{" "}
                <strong style={{ color: "var(--accent-secondary)" }}>{uploadResult.quality_score}%</strong>
              </div>
            </div>
            <button
              onClick={handleConfirm}
              disabled={busy}
              className="px-4 py-2 rounded-lg text-xs font-semibold text-white cursor-pointer"
              style={{ backgroundColor: "var(--accent-primary)" }}
            >
              Confirm & Store in Database
            </button>
          </div>

          {/* Compatibility Report */}
          <div className="p-3 rounded-lg border text-xs" style={{ borderColor: "var(--border-subtle)", backgroundColor: "rgba(255,255,255,0.02)" }}>
            <div className="font-semibold mb-1 flex items-center gap-1.5">
              <AlertCircle className="w-4 h-4" style={{ color: "var(--accent-secondary)" }} />
              <span>Model Compatibility Report</span>
            </div>
            <div>Supported Analyses: {uploadResult.compatibility_report.supported_analyses?.join(", ") || "Basic Telemetry Storage"}</div>
            {uploadResult.compatibility_report.missing_ai4i_features?.length > 0 && (
              <div className="text-amber-400 mt-1">
                Missing for AI4I Failure Classifier: {uploadResult.compatibility_report.missing_ai4i_features.join(", ")}
              </div>
            )}
          </div>

          {/* Column Mappings */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2">
            {uploadResult.mappings.map((m: any) => (
              <div key={m.source_column} className="p-2.5 rounded border text-xs flex items-center justify-between gap-2" style={{ borderColor: "var(--border-subtle)" }}>
                <div className="truncate">
                  <div className="font-mono-tech font-semibold truncate">{m.source_column}</div>
                  <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>{m.detected_dtype}</div>
                </div>
                <select
                  value={mappings[m.source_column] || ""}
                  onChange={(e) => setMappings((prev) => ({ ...prev, [m.source_column]: e.target.value }))}
                  className="text-xs px-2 py-1 rounded border outline-none"
                  style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
                >
                  {TARGET_FIELDS.map((tf) => (
                    <option key={tf} value={tf}>
                      {tf || "(Ignore)"}
                    </option>
                  ))}
                </select>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Dataset History */}
      <div className="titan-panel rounded-xl p-5">
        <div className="flex items-center gap-2 mb-3">
          <Database className="w-4 h-4" style={{ color: "var(--accent-secondary)" }} />
          <h2 className="text-xs font-orbitron tracking-widest">REGISTERED DATASETS</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b text-[10px] uppercase" style={{ borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}>
              <tr>
                <th className="p-2.5">Name</th>
                <th className="p-2.5">Format</th>
                <th className="p-2.5">Rows</th>
                <th className="p-2.5">Quality</th>
                <th className="p-2.5">Supported Analyses</th>
                <th className="p-2.5">Status</th>
              </tr>
            </thead>
            <tbody>
              {datasets.map((d) => (
                <tr key={d.id} className="border-b last:border-0" style={{ borderColor: "var(--border-subtle)" }}>
                  <td className="p-2.5 font-medium">
                    {d.name}
                    {d.is_synthetic && <span className="ml-2 text-[10px] text-amber-400">(Synthetic)</span>}
                  </td>
                  <td className="p-2.5 font-mono-tech">{d.file_format}</td>
                  <td className="p-2.5 font-mono-tech">{d.row_count}</td>
                  <td className="p-2.5 font-mono-tech">{d.quality_score}%</td>
                  <td className="p-2.5">{(d.supported_analyses || []).join(", ")}</td>
                  <td className="p-2.5 font-mono-tech" style={{ color: "var(--accent-secondary)" }}>{d.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
