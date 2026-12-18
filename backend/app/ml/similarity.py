"""
Historical Pattern Similarity Engine using standardized numerical vectors
and Cosine Similarity / Nearest Neighbors.
"""

from typing import Dict, Any, List
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity


FEATURE_KEYS = [
    "air_temperature",
    "process_temperature",
    "rotational_speed",
    "torque",
    "tool_wear",
]


def find_similar_incidents(
    target_reading: Dict[str, Any],
    historical_incidents: List[Dict[str, Any]],
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    """
    Finds the most similar historical operating conditions to the target reading.
    Future outcomes (downtime, repair cost, action) are kept strictly separate
    from the similarity feature vectors.
    """
    if not historical_incidents:
        return []

    target_vec = np.array([[float(target_reading.get(k) or 0.0) for k in FEATURE_KEYS]], dtype=float)
    hist_matrix = np.array(
        [[float(inc.get("snapshot", {}).get(k) or 0.0) for k in FEATURE_KEYS] for inc in historical_incidents],
        dtype=float,
    )

    combined = np.vstack([target_vec, hist_matrix])
    scaler = StandardScaler()
    scaled = scaler.fit_transform(combined)

    t_scaled = scaled[0:1]
    h_scaled = scaled[1:]

    sims = cosine_similarity(t_scaled, h_scaled)[0]
    ranked_indices = np.argsort(-sims)[:top_k]

    results = []
    for idx in ranked_indices:
        inc = historical_incidents[int(idx)]
        score = max(0.0, min(1.0, float((sims[int(idx)] + 1.0) / 2.0)))
        results.append(
            {
                "incident_id": inc.get("id"),
                "machine_code": inc.get("machine_code"),
                "machine_name": inc.get("machine_name"),
                "similarity_score": round(score * 100.0, 1),
                "snapshot": inc.get("snapshot", {}),
                "symptoms": inc.get("symptoms"),
                "failure_category": inc.get("failure_category"),
                "maintenance_action": inc.get("action_taken"),
                "downtime_hours": inc.get("downtime_hours"),
                "repair_cost_inr": inc.get("cost_inr"),
                "outcome": inc.get("outcome"),
                "maintenance_date": inc.get("maintenance_date"),
                "is_historical_sequence": bool(inc.get("is_historical_sequence", False)),
            }
        )

    return results
