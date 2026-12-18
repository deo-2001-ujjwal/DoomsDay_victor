"""
Real-time ML Prediction, Out-of-Distribution Check, and Explainable AI (XAI) Engine.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import joblib
import numpy as np
import pandas as pd

from app.ml.trainer import AI4I_ALL_FEATURES, AI4I_NUMERIC_FEATURES


PHYSICAL_BOUNDS = {
    "Air temperature [K]": (250.0, 360.0),
    "Process temperature [K]": (250.0, 400.0),
    "Rotational speed [rpm]": (0.0, 6000.0),
    "Torque [Nm]": (0.0, 250.0),
    "Tool wear [min]": (0.0, 600.0),
}

_MODEL_CACHE: Dict[str, Dict[str, Any]] = {}


def load_model_bundle(artifact_path: str) -> Dict[str, Any]:
    if artifact_path not in _MODEL_CACHE:
        _MODEL_CACHE[artifact_path] = joblib.load(artifact_path)
    return _MODEL_CACHE[artifact_path]


def clear_model_cache():
    _MODEL_CACHE.clear()


def validate_physical_inputs(params: Dict[str, Any]) -> List[str]:
    errors = []
    for field, (low, high) in PHYSICAL_BOUNDS.items():
        if field in params and params[field] is not None:
            val = float(params[field])
            if val < low or val > high:
                errors.append(f"{field} ({val}) is outside physically valid bounds [{low}, {high}].")
    return errors


def check_ood(params: Dict[str, Any], feature_stats: Dict[str, Dict[str, float]]) -> List[Dict[str, Any]]:
    warnings = []
    for field, stats in feature_stats.items():
        if field in params and params[field] is not None:
            val = float(params[field])
            if val < stats["min"] or val > stats["max"]:
                warnings.append(
                    {
                        "feature": field,
                        "value": val,
                        "training_min": stats["min"],
                        "training_max": stats["max"],
                        "severity": "out_of_range",
                        "message": f"{field}={val} is outside training range [{stats['min']}, {stats['max']}].",
                    }
                )
            elif val < stats["p05"] or val > stats["p95"]:
                warnings.append(
                    {
                        "feature": field,
                        "value": val,
                        "training_p05": stats["p05"],
                        "training_p95": stats["p95"],
                        "severity": "tail_distribution",
                        "message": f"{field}={val} is in extreme 5% tail of training distribution.",
                    }
                )
    return warnings


def _infer_probable_failure_category(params: Dict[str, Any], prob: float) -> Optional[str]:
    if prob < 0.25:
        return None
    air_t = float(params.get("Air temperature [K]", 300.0))
    proc_t = float(params.get("Process temperature [K]", 310.0))
    rpm = float(params.get("Rotational speed [rpm]", 1500.0))
    torque = float(params.get("Torque [Nm]", 40.0))
    wear = float(params.get("Tool wear [min]", 50.0))
    mtype = str(params.get("Type", "M"))

    power_w = torque * (rpm * 2 * np.pi / 60.0)
    overstrain_thresh = 11000 if mtype == "L" else (12000 if mtype == "M" else 13000)

    scores = {
        "Tool Wear Failure (TWF)": max(0.0, (wear - 170.0) / 80.0),
        "Heat Dissipation Failure (HDF)": max(0.0, (9.5 - (proc_t - air_t)) / 3.0) + max(0.0, (1420.0 - rpm) / 200.0),
        "Power Failure (PWF)": max(0.0, (3700.0 - power_w) / 1000.0) + max(0.0, (power_w - 8500.0) / 1500.0),
        "Overstrain Failure (OSF)": max(0.0, ((wear * torque) - overstrain_thresh * 0.85) / 3000.0),
    }
    best_cat, best_score = max(scores.items(), key=lambda kv: kv[1])
    return best_cat if best_score > 0.1 else "Elevated Combined Stress"


def compute_local_explanations(
    bundle: Dict[str, Any],
    row_df: pd.DataFrame,
    base_prob: float,
) -> List[Dict[str, Any]]:
    """
    Computes dynamic local feature attributions from the actual trained model
    by measuring the marginal probability delta when each feature is set to
    its training baseline (mean for numeric, mode 'M' for Type).
    """
    pipe = bundle["pipeline"]
    feature_stats = bundle.get("feature_stats", {})

    baseline_row = row_df.copy()
    for col in AI4I_NUMERIC_FEATURES:
        if col in feature_stats:
            baseline_row[col] = feature_stats[col]["mean"]
    baseline_row["Type"] = "M"
    baseline_prob = float(pipe.predict_proba(baseline_row)[0, 1])

    contributions = []
    for col in AI4I_ALL_FEATURES:
        cf_row = row_df.copy()
        if col == "Type":
            cf_row[col] = "M"
        elif col in feature_stats:
            cf_row[col] = feature_stats[col]["mean"]

        cf_prob = float(pipe.predict_proba(cf_row)[0, 1])
        delta = base_prob - cf_prob

        observed = row_df[col].iloc[0]
        baseline_val = feature_stats[col]["mean"] if col in feature_stats else "M"
        contributions.append(
            {
                "feature": col,
                "observed_value": float(observed) if col != "Type" else str(observed),
                "baseline_value": baseline_val,
                "contribution": round(delta, 4),
                "direction": "increases_risk" if delta > 0.005 else ("decreases_risk" if delta < -0.005 else "neutral"),
            }
        )

    contributions.sort(key=lambda x: abs(x["contribution"]), reverse=True)
    return contributions


def predict_failure(
    params: Dict[str, Any],
    artifact_path: str,
    threshold: float = 0.5,
) -> Dict[str, Any]:
    phys_errors = validate_physical_inputs(params)
    if phys_errors:
        raise ValueError("; ".join(phys_errors))

    bundle = load_model_bundle(artifact_path)
    pipe = bundle["pipeline"]
    feature_stats = bundle.get("feature_stats", {})

    row_data = {
        "Type": str(params.get("Type", "M")),
        "Air temperature [K]": float(params.get("Air temperature [K]", 300.0)),
        "Process temperature [K]": float(params.get("Process temperature [K]", 310.0)),
        "Rotational speed [rpm]": float(params.get("Rotational speed [rpm]", 1500.0)),
        "Torque [Nm]": float(params.get("Torque [Nm]", 40.0)),
        "Tool wear [min]": float(params.get("Tool wear [min]", 50.0)),
    }
    row_df = pd.DataFrame([row_data])[AI4I_ALL_FEATURES]

    prob = float(pipe.predict_proba(row_df)[0, 1])
    predicted_failure = prob >= threshold
    ood_warnings = check_ood(row_data, feature_stats)
    contributions = compute_local_explanations(bundle, row_df, prob)
    probable_category = _infer_probable_failure_category(row_data, prob)

    return {
        "failure_probability": round(prob, 4),
        "predicted_failure": bool(predicted_failure),
        "alert_threshold": threshold,
        "probable_category": probable_category,
        "contributing_factors": contributions,
        "ood_warnings": ood_warnings,
        "model_algorithm": bundle.get("algorithm", "Unknown"),
        "model_version": bundle.get("version", "1.0.0"),
        "explanation_disclaimer": "Feature contributions are model explanations, not confirmed physical root causes.",
    }
