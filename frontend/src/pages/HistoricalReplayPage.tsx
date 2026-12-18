import React, { useEffect, useState } from "react";
import ReactECharts from "echarts-for-react";
import { History, Play, Pause, RotateCcw, SkipForward } from "lucide-react";
import api from "../services/api";

export const HistoricalReplayPage: React.FC = () => {
  const [units, setUnits] = useState<any[]>([]);
  const [selectedUnit, setSelectedUnit] = useState<number>(1);
  const [replayData, setReplayData] = useState<any>(null);
  const [cursor, setCursor] = useState<number>(10);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState<number>(5);

  useEffect(() => {
    api.get("/ml/replay/units").then((r) => setUnits(r.data.units || [])).catch(() => {});
  }, []);

  useEffect(() => {
    api
      .get(`/ml/replay/unit/${selectedUnit}`)
      .then((r) => {
        setReplayData(r.data);
        setCursor(15);
        setPlaying(false);
      })
      .catch(() => {});
  }, [selectedUnit]);

  useEffect(() => {
    if (!playing || !replayData) return;
    const total = replayData.records.length;
    const iv = setInterval(() => {
      setCursor((prev) => {
        if (prev >= total) {
          setPlaying(false);
          return total;
        }
        return Math.min(total, prev + Math.max(1, Math.round(speed / 2)));
      });
    }, 350);
    return () => clearInterval(iv);
  }, [playing, speed, replayData]);

  const visible = replayData ? replayData.records.slice(0, cursor) : [];
  const currentRec = visible[visible.length - 1];

  const chartOption = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: "#9CA3AF", fontSize: 10 } },
    grid: { left: 45, right: 45, top: 32, bottom: 28 },
    xAxis: {
      type: "category",
      data: visible.map((r: any) => `C-${r.cycle}`),
      axisLabel: { color: "#9CA3AF", fontSize: 10 },
    },
    yAxis: [
      { type: "value", name: "Health / RUL", axisLabel: { color: "#9CA3AF", fontSize: 10 }, splitLine: { lineStyle: { color: "rgba(255,255,255,0.06)" } } },
    ],
    series: [
      { name: "Health Index", type: "line", smooth: true, data: visible.map((r: any) => r.health_index), itemStyle: { color: "#10B981" } },
      { name: "Predicted RUL (cycles)", type: "line", smooth: true, data: visible.map((r: any) => r.predicted_rul_cycles), itemStyle: { color: "#51E5FF" } },
      { name: "Actual RUL (cycles)", type: "line", smooth: true, lineStyle: { type: "dashed" }, data: visible.map((r: any) => r.actual_rul_cycles), itemStyle: { color: "#F59E0B" } },
    ],
  };

  const skipToWarning = () => {
    const wCycle = replayData?.summary?.first_significant_warning_cycle;
    if (wCycle) setCursor(wCycle);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <History className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
            <span>Historical Failure Replay & RUL</span>
          </h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Run-to-failure lifecycle replay (C-MAPSS synthetic demo). Future records are hidden until the replay cursor reaches them. Units are strictly in cycles.
          </p>
        </div>

        <select
          value={selectedUnit}
          onChange={(e) => setSelectedUnit(Number(e.target.value))}
          className="text-xs px-3 py-2 rounded-lg border outline-none"
          style={{ backgroundColor: "var(--bg-panel)", borderColor: "var(--border-subtle)" }}
        >
          {units.map((u) => (
            <option key={u.unit_id} value={u.unit_id}>
              Unit #{u.unit_id} ({u.total_cycles} cycles)
            </option>
          ))}
        </select>
      </div>

      {/* Playback Controls */}
      <div className="titan-panel rounded-xl p-4 flex flex-wrap items-center gap-3 text-xs">
        <button
          onClick={() => setPlaying(!playing)}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded text-white font-semibold cursor-pointer"
          style={{ backgroundColor: "var(--accent-primary)" }}
        >
          {playing ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
          <span>{playing ? "Pause" : "Play"}</span>
        </button>
        <button
          onClick={() => {
            setPlaying(false);
            setCursor(10);
          }}
          className="flex items-center gap-1 px-3 py-1.5 rounded border hover:bg-white/5 cursor-pointer"
          style={{ borderColor: "var(--border-subtle)" }}
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Restart</span>
        </button>
        <button
          onClick={skipToWarning}
          className="flex items-center gap-1 px-3 py-1.5 rounded border hover:bg-white/5 cursor-pointer"
          style={{ borderColor: "var(--border-subtle)" }}
        >
          <SkipForward className="w-3.5 h-3.5" />
          <span>Skip to Warning</span>
        </button>

        <div className="flex items-center gap-1">
          {[1, 5, 10, 50].map((sp) => (
            <button
              key={sp}
              onClick={() => setSpeed(sp)}
              className={`px-2 py-1 rounded border font-mono-tech cursor-pointer ${speed === sp ? "bg-white/15" : "opacity-60"}`}
              style={{ borderColor: "var(--border-subtle)" }}
            >
              {sp}x
            </button>
          ))}
        </div>

        {replayData && (
          <div className="ml-auto font-mono-tech" style={{ color: "var(--accent-secondary)" }}>
            Cycle {currentRec?.cycle ?? 0} / {replayData.total_cycles} cycles
          </div>
        )}
      </div>

      {/* Live Telemetry & RUL */}
      {currentRec && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          {[
            { label: "Current Cycle", value: `${currentRec.cycle} cycles` },
            { label: "Health Index", value: `${currentRec.health_index}%` },
            { label: "Predicted RUL", value: `${currentRec.predicted_rul_cycles ?? "-"} cycles` },
            { label: "Vibration", value: `${currentRec.sensor_vibration}` },
            { label: "Status", value: currentRec.warning_flag ? "WARNING" : currentRec.anomaly_flag ? "ANOMALY" : "NOMINAL" },
          ].map((item) => (
            <div key={item.label} className="titan-panel rounded-xl p-3.5">
              <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>{item.label}</div>
              <div className="font-mono-tech text-base font-bold mt-1">{item.value}</div>
            </div>
          ))}
        </div>
      )}

      <div className="titan-panel rounded-xl p-5">
        <div className="text-xs font-orbitron tracking-widest mb-2" style={{ color: "var(--accent-secondary)" }}>
          DEGRADATION TRAJECTORY & REMAINING USEFUL LIFE (CYCLES)
        </div>
        <ReactECharts option={chartOption} style={{ height: 300 }} />
      </div>

      {replayData && cursor >= replayData.total_cycles && (
        <div className="titan-panel rounded-xl p-5 grid grid-cols-2 md:grid-cols-5 gap-3 text-xs border-emerald-500/40">
          <div><span style={{ color: "var(--text-muted)" }}>First Anomaly:</span> <strong className="font-mono-tech">Cycle {replayData.summary.first_detected_anomaly_cycle ?? "-"}</strong></div>
          <div><span style={{ color: "var(--text-muted)" }}>First Warning:</span> <strong className="font-mono-tech">Cycle {replayData.summary.first_significant_warning_cycle ?? "-"}</strong></div>
          <div><span style={{ color: "var(--text-muted)" }}>Failure Point:</span> <strong className="font-mono-tech">Cycle {replayData.summary.actual_failure_cycle}</strong></div>
          <div><span style={{ color: "var(--text-muted)" }}>Advance Warning:</span> <strong className="font-mono-tech text-emerald-400">{replayData.summary.advance_warning_cycles} cycles</strong></div>
          <div><span style={{ color: "var(--text-muted)" }}>False Alarms:</span> <strong className="font-mono-tech">{replayData.summary.false_alarms}</strong></div>
        </div>
      )}
    </div>
  );
};
