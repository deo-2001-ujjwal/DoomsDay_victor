"""
Financial Risk & Maintenance Cost Intelligence (INR default).
Implements exact equations from Section 16:
- Breakdown Cost = (Downtime Hours * Production Loss Per Hour) + Emergency Repair Cost
- Expected Breakdown Loss = Failure Probability * Breakdown Cost
- Expected Net Savings = (Baseline Prob - Post-Maintenance Prob) * Breakdown Cost - Total Planned Maintenance Cost
"""

from typing import Dict, Any, List


def calculate_machine_financials(
    failure_probability: float,
    production_loss_per_hour: float,
    expected_downtime_hours: float,
    emergency_repair_cost: float,
    planned_maintenance_cost: float,
    spare_part_cost: float,
    labour_cost: float,
    post_maintenance_risk: float,
    is_scenario_override: bool = False,
) -> Dict[str, Any]:
    total_planned_cost = planned_maintenance_cost + spare_part_cost + labour_cost
    breakdown_cost = (expected_downtime_hours * production_loss_per_hour) + emergency_repair_cost
    expected_breakdown_loss = failure_probability * breakdown_cost

    risk_delta = max(0.0, failure_probability - post_maintenance_risk)
    expected_net_savings = (risk_delta * breakdown_cost) - total_planned_cost

    # Best-case (50% faster recovery, 0.7x emergency cost) & Worst-case (1.5x downtime, 1.3x emergency cost)
    best_case_loss = failure_probability * ((expected_downtime_hours * 0.5 * production_loss_per_hour) + emergency_repair_cost * 0.7)
    worst_case_loss = failure_probability * ((expected_downtime_hours * 1.5 * production_loss_per_hour) + emergency_repair_cost * 1.3)

    # Delayed maintenance penalty (25% escalation in probability capped at 0.99)
    delayed_prob = min(0.99, failure_probability * 1.25 + 0.05)
    delayed_loss = delayed_prob * breakdown_cost
    cost_of_delay = max(0.0, delayed_loss - expected_breakdown_loss)

    return {
        "currency": "INR",
        "baseline_probability": round(failure_probability, 4),
        "post_maintenance_probability": round(post_maintenance_risk, 4),
        "breakdown_cost_inr": round(breakdown_cost, 2),
        "expected_breakdown_loss_inr": round(expected_breakdown_loss, 2),
        "total_planned_maintenance_cost_inr": round(total_planned_cost, 2),
        "expected_net_savings_inr": round(expected_net_savings, 2),
        "cost_of_delayed_maintenance_inr": round(cost_of_delay, 2),
        "best_case_loss_inr": round(best_case_loss, 2),
        "worst_case_loss_inr": round(worst_case_loss, 2),
        "is_user_defined_scenario": is_scenario_override,
        "horizon_label": "Single Maintenance Cycle Horizon",
    }
