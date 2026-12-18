import React, { useEffect, useState, useCallback } from "react";
import ReactFlow, { Background, Controls, Node, Edge, MarkerType } from "reactflow";
import "reactflow/dist/style.css";
import { GitBranch, Zap, Plus } from "lucide-react";
import api, { formatINR } from "../services/api";
import { useAppStore } from "../stores/appStore";

export const DependencyMapPage: React.FC = () => {
  const { theme, reducedMotion } = useAppStore();
  const [rawMachines, setRawMachines] = useState<any[]>([]);
  const [rawConns, setRawConns] = useState<any[]>([]);
  const [selectedMachineId, setSelectedMachineId] = useState<number | null>(null);
  const [simResult, setSimResult] = useState<any>(null);
  const [newConn, setNewConn] = useState({ source_machine_id: 0, target_machine_id: 0, connection_type: "primary" });

  const loadGraph = useCallback(() => {
    api.get("/ops/dependencies").then((r) => {
      setRawMachines(r.data.machines);
      setRawConns(r.data.connections);
      if (r.data.machines.length >= 2 && newConn.source_machine_id === 0) {
        setNewConn({
          source_machine_id: r.data.machines[0].id,
          target_machine_id: r.data.machines[1].id,
          connection_type: "primary",
        });
      }
    });
  }, []);

  useEffect(() => {
    loadGraph();
  }, [loadGraph]);

  const handleSimulateFailure = async (machineId: number) => {
    setSelectedMachineId(machineId);
    const res = await api.post(`/ops/dependencies/simulate-failure/${machineId}?downtime_hours=8`);
    setSimResult(res.data);
  };

  const handleAddConnection = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newConn.source_machine_id === newConn.target_machine_id) return;
    await api.post("/ops/dependencies", newConn);
    loadGraph();
  };

  // Show machines participating in dependencies (or first 10)
  const connectedIds = new Set<number>();
  rawConns.forEach((c) => {
    connectedIds.add(c.source_machine_id);
    connectedIds.add(c.target_machine_id);
  });
  const displayMachines = rawMachines.filter((m) => connectedIds.has(m.id));
  const nodesToRender = displayMachines.length > 0 ? displayMachines : rawMachines.slice(0, 8);

  const blockedSet = new Set<number>(simResult?.blocked_machine_ids || []);
  const reroutedSet = new Set<number>(simResult?.rerouted_machine_ids || []);

  const nodes: Node[] = nodesToRender.map((m, idx) => {
    const isFailed = m.id === simResult?.failed_machine_id;
    const isBlocked = blockedSet.has(m.id);
    const isRerouted = reroutedSet.has(m.id);

    const borderColor = isFailed
      ? "#EF4444"
      : isBlocked
      ? "#F59E0B"
      : isRerouted
      ? "#10B981"
      : theme === "stark"
      ? "#E1062C"
      : "#00C878";

    return {
      id: String(m.id),
      position: { x: (idx % 4) * 230 + 30, y: Math.floor(idx / 4) * 140 + 40 },
      data: {
        label: (
          <div className="text-left">
            <div className="font-mono-tech text-[11px] font-bold">{m.machine_code}</div>
            <div className="text-xs font-semibold truncate max-w-[150px]">{m.name}</div>
            <div className="text-[10px] opacity-75">
              {isFailed ? "SIMULATED FAILURE" : isBlocked ? "BLOCKED DOWNSTREAM" : isRerouted ? "BACKUP REROUTED" : `${m.category} • ${m.health_score}%`}
            </div>
          </div>
        ),
      },
      style: {
        background: "#11161A",
        color: "#F3F4F6",
        border: `2px solid ${borderColor}`,
        borderRadius: 10,
        padding: 8,
        width: 180,
      },
    };
  });

  const edgeColor = theme === "stark" ? "#51E5FF" : "#39FF88";
  const edges: Edge[] = rawConns.map((c) => {
    const isBroken = simResult && (c.source_machine_id === simResult.failed_machine_id || c.target_machine_id === simResult.failed_machine_id);
    return {
      id: `e-${c.id}`,
      source: String(c.source_machine_id),
      target: String(c.target_machine_id),
      label: c.connection_type,
      animated: !reducedMotion && !isBroken,
      style: {
        stroke: isBroken ? "#EF4444" : c.connection_type === "backup" ? "#F59E0B" : edgeColor,
        strokeWidth: 2,
        strokeDasharray: c.connection_type === "backup" ? "5 5" : undefined,
      },
      markerEnd: { type: MarkerType.ArrowClosed, color: isBroken ? "#EF4444" : edgeColor },
    };
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <GitBranch className="w-6 h-6" style={{ color: "var(--accent-secondary)" }} />
            <span>Factory Dependency Map</span>
          </h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Click any machine node or select below to simulate operational route disruption & backup capacity
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={selectedMachineId ?? ""}
            onChange={(e) => e.target.value && handleSimulateFailure(Number(e.target.value))}
            className="text-xs px-3 py-2 rounded-lg border outline-none"
            style={{ backgroundColor: "var(--bg-panel)", borderColor: "var(--border-subtle)" }}
          >
            <option value="">Simulate Failure on Machine...</option>
            {nodesToRender.map((m) => (
              <option key={m.id} value={m.id}>
                {m.machine_code} — {m.name}
              </option>
            ))}
          </select>
          {simResult && (
            <button
              onClick={() => {
                setSimResult(null);
                setSelectedMachineId(null);
              }}
              className="px-3 py-2 rounded-lg border text-xs cursor-pointer hover:bg-white/5"
              style={{ borderColor: "var(--border-subtle)" }}
            >
              Clear Simulation
            </button>
          )}
        </div>
      </div>

      {/* Simulation Impact Banner */}
      {simResult && (
        <div className="titan-panel rounded-xl p-4 grid grid-cols-2 md:grid-cols-4 gap-3 text-xs border-red-500/40">
          <div>
            <div style={{ color: "var(--text-muted)" }}>Capacity Reduction</div>
            <div className="font-mono-tech text-lg font-bold text-red-400">{simResult.capacity_reduction_pct}%</div>
          </div>
          <div>
            <div style={{ color: "var(--text-muted)" }}>Est. 8h Downtime Loss</div>
            <div className="font-mono-tech text-lg font-bold">{formatINR(simResult.estimated_downtime_loss_inr)}</div>
          </div>
          <div>
            <div style={{ color: "var(--text-muted)" }}>Blocked / Rerouted</div>
            <div className="font-mono-tech text-sm font-bold">
              {simResult.blocked_machine_ids.length} Blocked / {simResult.rerouted_machine_ids.length} Rerouted
            </div>
          </div>
          <div>
            <div style={{ color: "var(--text-muted)" }}>Single Points of Failure</div>
            <div className="font-mono-tech text-sm font-bold">{simResult.single_points_of_failure.length} Nodes</div>
          </div>
          <div className="col-span-2 md:col-span-4 text-[11px]" style={{ color: "var(--text-muted)" }}>
            <Zap className="w-3.5 h-3.5 inline mr-1" />
            {simResult.note}
          </div>
        </div>
      )}

      {/* React Flow Canvas */}
      <div className="titan-panel rounded-xl overflow-hidden" style={{ height: 420 }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodeClick={(_, node) => handleSimulateFailure(Number(node.id))}
          fitView
        >
          <Background color="rgba(255,255,255,0.06)" gap={20} />
          <Controls />
        </ReactFlow>
      </div>

      {/* Add Dependency Connection */}
      <form onSubmit={handleAddConnection} className="titan-panel rounded-xl p-4 flex flex-wrap items-center gap-3 text-xs">
        <span className="font-semibold">Add Dependency Link:</span>
        <select
          value={newConn.source_machine_id}
          onChange={(e) => setNewConn({ ...newConn, source_machine_id: Number(e.target.value) })}
          className="px-2.5 py-1.5 rounded border outline-none"
          style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
        >
          {rawMachines.map((m) => (
            <option key={m.id} value={m.id}>{m.machine_code} — {m.name}</option>
          ))}
        </select>
        <span>→</span>
        <select
          value={newConn.target_machine_id}
          onChange={(e) => setNewConn({ ...newConn, target_machine_id: Number(e.target.value) })}
          className="px-2.5 py-1.5 rounded border outline-none"
          style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
        >
          {rawMachines.map((m) => (
            <option key={m.id} value={m.id}>{m.machine_code} — {m.name}</option>
          ))}
        </select>
        <select
          value={newConn.connection_type}
          onChange={(e) => setNewConn({ ...newConn, connection_type: e.target.value })}
          className="px-2.5 py-1.5 rounded border outline-none"
          style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}
        >
          <option value="primary">primary</option>
          <option value="backup">backup</option>
          <option value="parallel">parallel</option>
        </select>
        <button type="submit" className="px-3 py-1.5 rounded text-white font-semibold flex items-center gap-1 cursor-pointer" style={{ backgroundColor: "var(--accent-primary)" }}>
          <Plus className="w-3.5 h-3.5" />
          <span>Connect</span>
        </button>
      </form>
    </div>
  );
};
