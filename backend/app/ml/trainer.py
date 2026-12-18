"""
Machine Learning Training & Inference Engine for TITAN AI.
Implements:
1. Failure Classification (Logistic Regression, Random Forest, HistGradientBoosting/XGBoost)
   - Zero target leakage (drops UDI, Product ID, Machine failure, TWF, HDF, PWF, OSF, RNF)
   - Preprocessing fit strictly on training split
   - Held-out test evaluation metrics (Precision, Recall, F1, ROC-AUC, PR-AUC, FPR, Brier, Confusion Matrix)
2. Anomaly Detection (Isolation Forest fit on healthy records)
3. Remaining Useful Life (RUL) Regression on C-MAPSS with asset-level GroupShuffleSplit
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier, IsolationForest, RandomForestRegressor
from sklearn.model_selection import train_test_split, GroupShuffleSplit
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    brier_score_loss,
    mean_absolute_error,
    root_mean_squared_error,
)

try:
    from xgboost import XGBClassifier
    HAS_XGBOOST = True
except Exception:
    HAS_XGBOOST = False


AI4I_NUMERIC_FEATURES = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]
AI4I_CATEGORICAL_FEATURES = ["Type"]
AI4I_ALL_FEATURES = AI4I_CATEGORICAL_FEATURES + AI4I_NUMERIC_FEATURES
AI4I_LEAKAGE_COLS = ["UDI", "Product ID", "Machine failure", "TWF", "HDF", "PWF", "OSF", "RNF"]

CMAPSS_FEATURES = [
    "cycle",
    "sensor_temp_inlet",
    "sensor_temp_hpc",
    "sensor_pressure_hpc",
    "sensor_core_rpm",
    "sensor_vibration",
]


def _build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), AI4I_NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore"), AI4I_CATEGORICAL_FEATURES),
        ]
    )


def _compute_feature_stats(df: pd.DataFrame) -> Dict[str, Dict[str, float]]:
    stats = {}
    for col in AI4I_NUMERIC_FEATURES:
        s = df[col].astype(float)
        stats[col] = {
            "min": round(float(s.min()), 3),
            "max": round(float(s.max()), 3),
            "mean": round(float(s.mean()), 3),
            "std": round(float(s.std()), 3),
            "p05": round(float(np.percentile(s, 5)), 3),
            "p95": round(float(np.percentile(s, 95)), 3),
        }
    return stats


def _evaluate_classifier(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4) if len(np.unique(y_true)) > 1 else 0.0,
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4) if len(np.unique(y_true)) > 1 else 0.0,
        "false_positive_rate": round(fpr, 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def train_ai4i_models(dataset_path: Path, models_dir: Path, is_synthetic: bool = True) -> List[Dict[str, Any]]:
    models_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(dataset_path)

    # Strict target leakage removal
    X = df[AI4I_ALL_FEATURES].copy()
    y = df["Machine failure"].astype(int).values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    feature_stats = _compute_feature_stats(X_train)

    candidates: List[Tuple[str, str, Any]] = [
        (
            "TITAN-LR-Baseline",
            "LogisticRegression",
            LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42),
        ),
        (
            "TITAN-RF-Classifier",
            "RandomForestClassifier",
            RandomForestClassifier(
                n_estimators=180,
                max_depth=12,
                class_weight="balanced",
                random_state=42,
                n_jobs=-1,
            ),
        ),
        (
            "TITAN-HGB-Classifier",
            "HistGradientBoostingClassifier",
            HistGradientBoostingClassifier(
                max_iter=180,
                max_depth=6,
                learning_rate=0.06,
                class_weight="balanced",
                random_state=42,
            ),
        ),
    ]

    if HAS_XGBOOST:
        pos_weight = float((y_train == 0).sum() / max(1, (y_train == 1).sum()))
        candidates.append(
            (
                "TITAN-XGB-Classifier",
                "XGBClassifier",
                XGBClassifier(
                    n_estimators=180,
                    max_depth=5,
                    learning_rate=0.06,
                    scale_pos_weight=pos_weight,
                    eval_metric="logloss",
                    random_state=42,
                ),
            )
        )

    results = []
    best_f1 = -1.0
    best_idx = 0

    for idx, (name, algo, clf) in enumerate(candidates):
        pipe = Pipeline([("prep", _build_preprocessor()), ("clf", clf)])
        pipe.fit(X_train, y_train)
        y_prob = pipe.predict_proba(X_test)[:, 1]
        metrics = _evaluate_classifier(y_test, y_prob, threshold=0.5)

        artifact_path = models_dir / f"{name.lower()}.joblib"
        bundle = {
            "pipeline": pipe,
            "feature_schema": AI4I_ALL_FEATURES,
            "numeric_features": AI4I_NUMERIC_FEATURES,
            "categorical_features": AI4I_CATEGORICAL_FEATURES,
            "feature_stats": feature_stats,
            "algorithm": algo,
            "version": "1.0.0",
            "is_synthetic_data": is_synthetic,
        }
        joblib.dump(bundle, artifact_path)

        if metrics["f1_score"] > best_f1:
            best_f1 = metrics["f1_score"]
            best_idx = idx

        results.append(
            {
                "name": name,
                "version": "1.0.0",
                "algorithm": algo,
                "task_type": "failure_classification",
                "dataset_name": dataset_path.name,
                "feature_schema": AI4I_ALL_FEATURES,
                "artifact_path": str(artifact_path),
                "is_active": False,
                "is_synthetic_data": is_synthetic,
                "metrics": metrics,
            }
        )

    results[best_idx]["is_active"] = True

    # Also train Isolation Forest on healthy training rows
    healthy_train = X_train[y_train == 0][AI4I_NUMERIC_FEATURES]
    iso_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("iso", IsolationForest(contamination=0.03, random_state=42, n_estimators=150)),
        ]
    )
    iso_pipe.fit(healthy_train)
    iso_path = models_dir / "titan-isolation-forest.joblib"
    joblib.dump(
        {
            "pipeline": iso_pipe,
            "features": AI4I_NUMERIC_FEATURES,
            "feature_stats": feature_stats,
            "version": "1.0.0",
        },
        iso_path,
    )

    results.append(
        {
            "name": "TITAN-IsolationForest",
            "version": "1.0.0",
            "algorithm": "IsolationForest",
            "task_type": "anomaly_detection",
            "dataset_name": dataset_path.name,
            "feature_schema": AI4I_NUMERIC_FEATURES,
            "artifact_path": str(iso_path),
            "is_active": True,
            "is_synthetic_data": is_synthetic,
            "metrics": {"extra_metrics": {"contamination": 0.03, "healthy_train_samples": int(len(healthy_train))}},
        }
    )

    return results


def train_rul_model(cmapss_path: Path, models_dir: Path, is_synthetic: bool = True) -> Dict[str, Any]:
    models_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(cmapss_path)

    X = df[CMAPSS_FEATURES].copy()
    y = df["rul"].astype(float).values
    groups = df["unit_id"].values

    # Asset-level train/test split — no unit leaks across train and test
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, test_idx = next(splitter.split(X, y, groups))

    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]

    rul_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("reg", RandomForestRegressor(n_estimators=150, max_depth=12, random_state=42, n_jobs=-1)),
        ]
    )
    rul_pipe.fit(X_train, y_train)
    y_pred = rul_pipe.predict(X_test)

    mae = float(mean_absolute_error(y_test, y_pred))
    rmse = float(root_mean_squared_error(y_test, y_pred))

    artifact_path = models_dir / "titan-rul-regressor.joblib"
    joblib.dump(
        {
            "pipeline": rul_pipe,
            "features": CMAPSS_FEATURES,
            "version": "1.0.0",
            "mae": mae,
            "rmse": rmse,
            "is_synthetic_data": is_synthetic,
        },
        artifact_path,
    )

    return {
        "name": "TITAN-RUL-Regressor",
        "version": "1.0.0",
        "algorithm": "RandomForestRegressor",
        "task_type": "rul_regression",
        "dataset_name": cmapss_path.name,
        "feature_schema": CMAPSS_FEATURES,
        "artifact_path": str(artifact_path),
        "is_active": True,
        "is_synthetic_data": is_synthetic,
        "metrics": {
            "mae": round(mae, 2),
            "rmse": round(rmse, 2),
            "extra_metrics": {
                "train_units": int(len(np.unique(groups[train_idx]))),
                "test_units": int(len(np.unique(groups[test_idx]))),
            },
        },
    }
