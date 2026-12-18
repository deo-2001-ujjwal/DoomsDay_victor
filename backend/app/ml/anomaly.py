"""
Anomaly Detection Engine for TITAN AI.
Combines:
1. Isolation Forest (multivariate)
2. Rolling statistical z-score baselines
3. EWMA (Exponentially Weighted Moving Average) drift detection
"""

from typing import Dict, Any, List, Optional
import joblib
import numpy as np
import pandas as pd

from app.ml.trainer import AI4I_NUMERIC_FEATURES


def detect_reading_anomalies(
    reading: Dict[str, Any],
    history: List[Dict[str, Any]],
    iso_artifact_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    anomalies: List[Dict[str, Any]] = []

    # 1. Rolling statistical + EWMA check per parameter
    param_labels = {
        "air_temperature": ("Air temperature [K]", "Air Temperature"),
        "process_temperature": ("Process temperature [K]", "Process Temperature"),
        "rotational_speed": ("Rotational speed [rpm]", "Rotational Speed"),
        "torque": ("Torque [Nm]", "Torque"),
        "tool_wear": ("Tool wear [min]", "Tool Wear"),
    }

    for key, (_, label) in param_labels.items():
        val = reading.get(key)
        if val is None:
            continue
        hist_vals = [float(h[key]) for h in history if h.get(key) is not None]
        if len(hist_vals) < 5:
            continue

        arr = np.array(hist_vals, dtype=float)
        mean = float(np.mean(arr))
        std = float(np.std(arr)) or 1e-6

        # EWMA over recent history
        alpha = 0.3
        ewma = arr[0]
        for v in arr[1:]:
            ewma = alpha * v + (1 - alpha) * ewma

        z_score = abs(float(val) - mean) / std
        ewma_dev_pct = abs(float(val) - ewma) / max(abs(ewma), 1e-3) * 100.0
        dev_pct = abs(float(val) - mean) / max(abs(mean), 1e-3) * 100.0

        if z_score >= 2.6:
            severity = "Critical" if z_score >= 4.0 else ("High" if z_score >= 3.2 else "Medium")
            anomaly_type = "Sudden Parameter Spike" if ewma_dev_pct > 15.0 else "Gradual Drift / Deviation"
            anomalies.append(
                {
                    "severity": severity,
                    "anomaly_type": anomaly_type,
                    "affected_parameter": label,
                    "expected_range": f"{round(mean - 2 * std, 1)} – {round(mean + 2 * std, 1)}",
                    "observed_value": round(float(val), 2),
                    "deviation_pct": round(dev_pct, 1),
                    "anomaly_score": round(min(1.0, z_score / 5.0), 3),
                    "recommended_action": f"Inspect {label.lower()} sensor calibration and mechanical load conditions.",
                }
            )

    # 2. Multivariate Isolation Forest check
    if iso_artifact_path:
        try:
            bundle = joblib.load(iso_artifact_path)
            pipe = bundle["pipeline"]
            row = pd.DataFrame(
                [
                    {
                        "Air temperature [K]": float(reading.get("air_temperature") or 300.0),
                        "Process temperature [K]": float(reading.get("process_temperature") or 310.0),
                        "Rotational speed [rpm]": float(reading.get("rotational_speed") or 1500.0),
                        "Torque [Nm]": float(reading.get("torque") or 40.0),
                        "Tool wear [min]": float(reading.get("tool_wear") or 50.0),
                    }
                ]
            )[AI4I_NUMERIC_FEATURES]
            pred = int(pipe.predict(row)[0])
            raw_score = float(-pipe.decision_function(row)[0])
            if pred == -1 and not anomalies:
                anomalies.append(
                    {
                        "severity": "High" if raw_score > 0.15 else "Medium",
                        "anomaly_type": "Multivariate Operating Anomaly (Isolation Forest)",
                        "affected_parameter": "Combined Telemetry Profile",
                        "expected_range": "Normal operating envelope",
                        "observed_value": round(raw_score, 3),
                        "deviation_pct": round(min(100.0, max(10.0, raw_score * 200.0)), 1),
                        "anomaly_score": round(min(1.0, max(0.5, 0.5 + raw_score)), 3),
                        "recommended_action": "Run full diagnostic inspection; multivariate combination deviates from healthy baseline.",
                    }
                )
        except Exception:
            pass

    return anomalies
