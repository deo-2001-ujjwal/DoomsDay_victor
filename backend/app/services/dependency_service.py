"""
Factory Dependency Graph Analysis using NetworkX.
Distinguishes operational dependency impacts from physical failure predictions.
"""

from typing import Dict, Any, List
import networkx as nx


def build_dependency_graph(machines: List[Dict[str, Any]], connections: List[Dict[str, Any]]) -> nx.DiGraph:
    G = nx.DiGraph()
    for m in machines:
        G.add_node(m["id"], **m)
    for c in connections:
        G.add_edge(
            c["source_machine_id"],
            c["target_machine_id"],
            id=c.get("id"),
            connection_type=c.get("connection_type", "primary"),
            capacity_share_pct=c.get("capacity_share_pct", 100.0),
            priority=c.get("priority", 1),
        )
    return G


def simulate_dependency_failure(
    failed_machine_id: int,
    machines: List[Dict[str, Any]],
    connections: List[Dict[str, Any]],
    downtime_hours: float = 8.0,
) -> Dict[str, Any]:
    G = build_dependency_graph(machines, connections)
    if failed_machine_id not in G:
        raise ValueError(f"Machine {failed_machine_id} not found in dependency graph.")

    # Identify single points of failure (articulation-like nodes in directed flow)
    spofs = []
    roots = [n for n, d in G.in_degree() if d == 0]
    sinks = [n for n, d in G.out_degree() if d == 0]

    for node in G.nodes():
        if node in roots or node in sinks:
            # Check if removing root/sink disconnects all paths
            H = G.copy()
            H.remove_node(node)
            has_path = any(
                nx.has_path(H, r, s)
                for r in roots if r != node
                for s in sinks if s != node
            )
            if not has_path and len(G.nodes()) > 2:
                spofs.append(node)
        else:
            H = G.copy()
            H.remove_node(node)
            has_path = any(
                nx.has_path(H, r, s)
                for r in roots
                for s in sinks
                if r in H and s in H
            )
            if not has_path:
                spofs.append(node)

    # Downstream machines reachable from failed machine
    downstream_ids = sorted(list(nx.descendants(G, failed_machine_id)))

    # Check which downstream machines still have an alternative active path from any root
    G_without_failed = G.copy()
    G_without_failed.remove_node(failed_machine_id)

    blocked_machine_ids = []
    rerouted_machine_ids = []
    backup_edges_used = []

    for d_id in downstream_ids:
        still_reachable = any(
            nx.has_path(G_without_failed, r, d_id)
            for r in roots
            if r != failed_machine_id and r in G_without_failed
        )
        if still_reachable:
            rerouted_machine_ids.append(d_id)
        else:
            blocked_machine_ids.append(d_id)

    for u, v, data in G_without_failed.edges(data=True):
        if data.get("connection_type") in ("backup", "parallel") and (u in rerouted_machine_ids or v in rerouted_machine_ids):
            backup_edges_used.append({"source_id": u, "target_id": v, "type": data.get("connection_type")})

    # Calculate capacity reduction & downtime loss
    total_capacity = sum(float(m.get("capacity_units_per_hr", 100.0)) for m in machines) or 1.0
    affected_set = {failed_machine_id} | set(blocked_machine_ids)
    lost_capacity = sum(
        float(G.nodes[nid].get("capacity_units_per_hr", 100.0))
        for nid in affected_set
        if nid in G.nodes
    )
    capacity_reduction_pct = min(100.0, round((lost_capacity / total_capacity) * 100.0, 1))

    hourly_loss_inr = sum(
        float(G.nodes[nid].get("hourly_revenue_inr", 25000.0))
        for nid in affected_set
        if nid in G.nodes
    )
    estimated_downtime_loss_inr = round(hourly_loss_inr * downtime_hours, 2)

    return {
        "failed_machine_id": failed_machine_id,
        "downstream_machine_ids": downstream_ids,
        "blocked_machine_ids": blocked_machine_ids,
        "rerouted_machine_ids": rerouted_machine_ids,
        "backup_routes_available": backup_edges_used,
        "single_points_of_failure": spofs,
        "capacity_reduction_pct": capacity_reduction_pct,
        "estimated_downtime_loss_inr": estimated_downtime_loss_inr,
        "downtime_hours_assumed": downtime_hours,
        "note": "Operational dependency impact reflects production routing topology, not physical failure propagation.",
    }
